"""Synthetic offline chains, authorization, exact supports and recovery."""
from copy import deepcopy
import json
import subprocess
import sys
import unittest
from jsonschema import ValidationError
from tests.curriculum import test_publication as historical
from tests.curriculum.test_publication import fixture, DATA_CLASS, QUOTE, ROOT
from contracts.curriculum import multi_unit as multi, publication
from contracts.extraction import raw
from contracts.extraction.contract import Rejected, encode
from contracts.review import knowledge


class MultiUnitTests(unittest.TestCase):
    def setUp(self):
        self.helper = historical.PublicationTests()
        self.helper.setUp()
        self.addCleanup(self.helper.doCleanups)
        self.root = self.helper.root
        self.registry = fixture('identity/fixtures/registry.json')
        self.inputs = []
        self.refs = []
        self.base_request = deepcopy(self.helper.request)
        for number in range(4):
            self.add_unit(number)
        self.auth = self.helper.authorize_curriculum(self.refs[0])
        self.auth.pop('validated_sha256')
        self.auth.update(contract_version=multi.VERSION, units=self.refs[:2], binding={
            'contract_version': '0.1.0', 'learner_id': 'synthetic-a', 'goal_id': 'ai901-a'})

    def add_unit(self, number, revision=False, data_class=DATA_CLASS):
        assignment = json.loads((self.root / 'assignment.json').read_bytes())
        originals = json.loads((self.root / 'originals.json').read_bytes())
        request = raw.prepare(self.root, assignment, originals, data_class)
        candidate = {k: self.base_request['candidate'][k] for k in raw.PROPOSAL_FIELDS}
        candidate['text'] = {0: 'The sample supplies recorded audio as recognizer input.',
                             1: 'The recognizer produces written text in the sample workflow.'}.get(
                                 number, candidate['text'] + f' Synthetic case {number}.')
        if revision:
            candidate['limitations'] = ['Recognition only; revised limitation.']
        candidate['evidence_quotes'] = [QUOTE]
        companion = {**candidate, 'text': 'The recording condition limits interpretation of this example.'}
        candidates = [candidate, companion] if number == 0 else [candidate]
        flags = [{'left': 0, 'right': 1, 'reason': 'Preserve the apparent difference in input-context interpretation.'}] if number == 0 else []
        batch = raw.publish(self.root, request, {'contract_version': raw.VERSION, 'input_sha256': request['input_sha256'],
              'candidates': candidates, 'coverage_gaps': self.base_request['coverage_gaps'], 'apparent_contradictions': flags})
        record = raw.load_verified_batch(self.root, request, batch['artifact_sha256'])
        auth = {**self.helper.review_auth, 'artifact_sha256': batch['artifact_sha256'],
                **{k: record['candidates'][0][k] for k in ('candidate_id', 'revision_id')}}
        self.helper.request = knowledge.prepare(self.root, assignment, originals, data_class, auth)
        review = self.helper.review()
        receipt = publication.publish_knowledge(self.root, self.helper.request, review['review_sha256'], data_class)
        curriculum = self.helper.authorize_curriculum(receipt)
        self.refs.append({k: receipt[k] for k in ('artifact_path', 'artifact_sha256')})
        self.refs[-1].update(scope=curriculum['scope'], competency=curriculum['competency'])
        self.inputs.append(dict(assignment=assignment, originals=originals, data_class=data_class,
                                review_authorization=auth, review_sha256=review['review_sha256']))

    def runner(self, auth=None, inputs=None):
        return multi.Curriculum(self.root, lambda: self.registry, 'synthetic-operator', auth or self.auth,
                                inputs if inputs is not None else self.inputs[:len((auth or self.auth)['units'])])

    def draft(self, request):
        return dict(contract_version=multi.VERSION, input_sha256=request['input_sha256'], unresolved_contradictions=[
            'The combination does not establish support beyond the recorded examples.'], assessments={
            'recognition': dict(contribution='Illustrates recorded transcription.', gap='Live recognition remains unaddressed.',
                                supporting_units=[u['reference']['artifact_sha256'] for u in request['units']]),
            'synthesis': dict(contribution=None, gap='Synthesis remains unsupported.', supporting_units=[])})

    def test_one_to_four_and_preservation(self):
        for count in range(1, 5):
            auth = {**self.auth, 'units': self.refs[:count]}
            runner = self.runner(auth)
            request, sources = runner.prepare()
            draft = self.draft(request)
            result = runner.project(request, draft, sources)
            self.assertEqual('partial', result['coverage'])
            self.assertEqual(auth, result['authorization'])
            self.assertEqual(draft['unresolved_contradictions'], result['unresolved_contradictions'])
            self.assertTrue(result['units'][0]['apparent_contradictions'])
            for unit in result['units']:
                self.assertEqual(self.base_request['candidate']['limitations'], unit['validated_knowledge']['raw_candidate']['limitations'])
                self.assertEqual(self.base_request['coverage_gaps'], unit['validated_knowledge']['raw_coverage_gaps'])
            receipt = runner.publish(draft)
            self.assertEqual(receipt, self.runner(auth).verify(receipt['artifact_sha256']))
            self.assertEqual(receipt, runner.publish(draft))
        for units in ([], self.refs + self.refs[:1]):
            with self.assertRaises(ValidationError):
                self.runner({**self.auth, 'units': units})

    def test_supports_and_binding(self):
        runner = self.runner(); request, sources = runner.prepare(); draft = self.draft(request)
        for supports, code in (([], 'E_SUPPORT_REQUIRED'), (['0'*64], 'E_SUPPORT_UNIT')):
            wrong = deepcopy(draft); wrong['assessments']['recognition']['supporting_units'] = supports
            with self.assertRaisesRegex(Rejected, code): runner.project(request, wrong, sources)
        wrong = deepcopy(draft); wrong['assessments']['recognition']['supporting_units'] *= 2
        with self.assertRaises(ValidationError): runner.project(request, wrong, sources)
        wrong = deepcopy(draft); wrong['assessments']['synthesis']['supporting_units'] = [self.refs[0]['artifact_sha256']]
        with self.assertRaisesRegex(Rejected, 'E_SUPPORT_REQUIRED'): runner.project(request, wrong, sources)
        wrong = deepcopy(draft); wrong['assessments'].pop('synthesis')
        with self.assertRaisesRegex(Rejected, 'E_OBJECTIVE_SET'): runner.project(request, wrong, sources)
        auth = deepcopy(self.auth); auth['objectives']['recognition']['prerequisites'] = []
        with self.assertRaisesRegex(Rejected, 'E_CURRICULUM_BINDING'): self.runner(auth).publish(draft)
        for item in draft['assessments'].values(): item.update(contribution=None, supporting_units=[])
        self.assertEqual('uncovered', runner.project(request, draft, sources)['coverage'])

    def test_duplicates_scope_competency_conflicting_revisions(self):
        for field, value, code in (('scope', {**self.auth['scope'], 'constraints': ['Different scope']}, 'E_CURRICULUM_SCOPE'),
                                    ('competency', {**self.auth['competency'], 'section': 'Other'}, 'E_COMPETENCY_SCOPE')):
            auth = deepcopy(self.auth); auth['units'][1][field] = value
            with self.assertRaisesRegex(Rejected, code): self.runner(auth).prepare()
        auth = deepcopy(self.auth); auth['units'][1] = {**auth['units'][0], 'artifact_path': self.refs[1]['artifact_path']}
        with self.assertRaisesRegex(Rejected, 'E_DUPLICATE_UNIT'): self.runner(auth).prepare()
        self.add_unit(0, revision=True)
        auth = {**self.auth, 'units': [self.refs[0], self.refs[-1]]}
        with self.assertRaisesRegex(Rejected, 'E_CONFLICTING_REVISION'):
            self.runner(auth, [self.inputs[0], self.inputs[-1]]).prepare()

    def test_current_permissions_and_integrity_on_recovery(self):
        runner = self.runner(); request, _ = runner.prepare(); receipt = runner.publish(self.draft(request))
        self.registry['grants'][0]['operations'].remove('context.read')
        with self.assertRaisesRegex(Rejected, 'E_OPERATION_DENIED'): runner.verify()
        self.registry['grants'][0]['operations'].append('context.read')
        path = self.root / receipt['artifact_path']; record = json.loads(path.read_bytes())
        record['units'][0]['validated_knowledge']['raw_candidate']['limitations'] = []
        path.write_bytes(encode(record))
        with self.assertRaisesRegex(Rejected, 'E_CURRICULUM_BINDING'): runner.verify()
        upstream = self.root / self.refs[1]['artifact_path']
        upstream.write_bytes(upstream.read_bytes()+b' ')
        with self.assertRaisesRegex(Rejected, 'E_VALIDATED_DIGEST'): runner.verify()

    def test_unauthorized_set_and_unapproved_review(self):
        with self.assertRaisesRegex(Rejected, 'E_UNIT_SET'): self.runner(inputs=self.inputs[:1]).prepare()
        with self.assertRaisesRegex(Rejected, 'E_VALIDATED_DIGEST'):
            self.runner(inputs=[self.inputs[2], self.inputs[1]]).prepare()
        self.helper.request = knowledge.prepare(self.root, **{
            k: self.inputs[0][k] for k in ('assignment', 'originals', 'data_class')}, authorization=self.inputs[0]['review_authorization'])
        old = self.root / self.refs[0]['artifact_path']
        old.unlink()
        # Review publisher is immutable: remove only the synthetic existing review to exercise rejection.
        review_path = publication.approved_projection(self.root, self.helper.request, self.inputs[0]['review_sha256'], DATA_CLASS)[1]['review']['review_path']
        (self.root / review_path).unlink()
        rejected = self.helper.review('rejected')
        inputs = deepcopy(self.inputs[:2]); inputs[0]['review_sha256'] = rejected['review_sha256']
        with self.assertRaisesRegex(Rejected, 'E_APPROVED_REVIEW_REQUIRED'): self.runner(inputs=inputs).prepare()

    def test_cli_fresh_process_recovery(self):
        runner = self.runner(); request, _ = runner.prepare(); draft = self.draft(request)
        for name, value in (('registry', self.registry), ('authorization', self.auth), ('units', self.inputs[:2])):
            self.helper.write(name+'.json', value)
        options = ['--workspace-root', str(self.root), '--principal', 'synthetic-operator']
        for name in ('registry', 'authorization', 'units'): options += ['--'+name, str(self.root/(name+'.json'))]
        def cli(command, payload=b''):
            result = subprocess.run([sys.executable, '-B', '-m', 'contracts.curriculum.multi_unit', command, *options],
                                    cwd=ROOT, input=payload, capture_output=True, timeout=20)
            self.assertEqual(0, result.returncode, result.stderr)
            return json.loads(result.stdout)
        self.assertEqual(request, cli('prepare'))
        receipt = cli('publish', encode(draft))
        self.assertEqual(receipt, cli('verify'))
        self.assertEqual({'existing_curriculum': receipt}, cli('prepare'))

    def test_public_reuse_is_current_and_bound_per_unit(self):
        self.add_unit(8, data_class='authorized-public')
        public = {'contract_version': '0.1.0', 'visibility': 'public', 'status': 'validated',
                  'reuse_authorized': True, 'provenance': 'Synthetic public fixture',
                  'artifact_sha256': self.refs[-1]['artifact_sha256'], 'applicable_goal_ids': ['ai901-a']}
        auth = {**self.auth, 'units': [self.refs[0], {**self.refs[-1], 'public_knowledge': public}]}
        inputs = [self.inputs[0], self.inputs[-1]]
        runner = self.runner(auth, inputs)
        request, _ = runner.prepare()
        receipt = runner.publish(self.draft(request))
        self.assertEqual(receipt, runner.verify())
        self.registry['grants'][0]['operations'].remove('knowledge.reuse')
        for action in (runner.prepare, runner.verify, lambda: runner.publish(self.draft(request))):
            with self.assertRaisesRegex(Rejected, 'E_OPERATION_DENIED'): action()
        self.registry['grants'][0]['operations'].append('knowledge.reuse')
        for field, value, error in (('applicable_goal_ids', ['practice-a'], Rejected),
                                    ('reuse_authorized', False, ValidationError),
                                    ('artifact_sha256', '0'*64, Rejected)):
            wrong = deepcopy(auth); wrong['units'][1]['public_knowledge'][field] = value
            with self.assertRaises(error): self.runner(wrong, inputs).verify()
        with self.assertRaisesRegex(Rejected, 'E_PUBLIC_REUSE_REQUIRED'):
            self.runner({**auth, 'units': [self.refs[0], self.refs[-1]]}, inputs).verify()

    def test_immutable_publication_retention_and_permissions(self):
        runner = self.runner(); request, sources = runner.prepare(); draft = self.draft(request)
        runner.publish(draft)
        changed = deepcopy(draft); changed['assessments']['recognition']['gap'] = 'A different gap.'
        with self.assertRaisesRegex(Rejected, 'E_PUBLICATION_COLLISION'): runner.publish(changed)
        changed = deepcopy(draft); changed['unresolved_contradictions'] = [QUOTE]
        with self.assertRaisesRegex(Rejected, 'E_CURRICULUM_RETENTION'): runner.project(request, changed, sources)
        self.registry['grants'][0]['operations'].remove('artifact.persist')
        with self.assertRaisesRegex(Rejected, 'E_OPERATION_DENIED'): runner.publish(draft)
