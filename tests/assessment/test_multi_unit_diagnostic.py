"""Offline A06 0.3.0 against genuine synthetic A02 publication chains."""
from copy import deepcopy
import json
import subprocess
import sys
import unittest

from contracts.assessment.diagnostic import Diagnostic, MULTI_VERSION
from contracts.extraction.contract import Rejected, encode, sha
from tests.curriculum import test_multi_unit as fixture
from test_diagnostic import example


class MultiUnitDiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.a02 = fixture.MultiUnitTests()
        self.a02.setUp()
        self.addCleanup(self.a02.doCleanups)
        self.a02.add_unit(1, data_class='authorized-public')
        public = {**self.a02.refs[-1], 'public_knowledge': {
            'contract_version': '0.1.0', 'visibility': 'public', 'status': 'validated',
            'reuse_authorized': True, 'provenance': 'Synthetic public fixture',
            'artifact_sha256': self.a02.refs[-1]['artifact_sha256'], 'applicable_goal_ids': ['ai901-a'],
        }}
        self.a02.auth['units'] = [self.a02.refs[0], public, self.a02.refs[2]]
        self.inputs = [self.a02.inputs[i] for i in (0, -1, 2)]
        self.publish()

    def publish(self, uncovered=False):
        runner = self.a02.runner(inputs=self.inputs)
        request, _ = runner.prepare()
        draft = self.a02.draft(request)
        draft['assessments']['recognition']['supporting_units'].pop()
        if uncovered:
            draft['assessments']['recognition'].update(contribution=None, supporting_units=[])
        receipt = runner.publish(draft)
        auth = self.a02.auth
        self.scope = dict(assignment_id='A080-B', binding=auth['binding'], competency=auth['competency'],
                          curriculum_authorization=auth,
                          curriculum={k: receipt[k] for k in ('artifact_path', 'artifact_sha256')})
        self.assignment = dict(self.scope, contract_version=MULTI_VERSION, data_class='authorized-synthetic',
                               evidence_status='simulated-approval')

    def fresh(self):
        return Diagnostic(self.a02.root, lambda: self.a02.registry, 'synthetic-operator',
                          self.assignment, lambda: self.inputs, 'simulated-approval', self.scope)

    def plan(self, assignment, units, curriculum):
        plan = example.generate(assignment, units[0]['validated_knowledge'], curriculum)
        plan['contract_version'] = MULTI_VERSION
        refs = [{'unit_sha256': u['reference']['artifact_sha256'],
                 'quote': u['validated_knowledge']['raw_candidate']['text']} for u in units]
        for item in plan['items']:
            item['support'] = deepcopy(refs[:2])
            for i, criterion in enumerate(plan['keys'][item['item_id']]['criteria']):
                criterion['support'] = [deepcopy(refs[i])]
        return plan

    def judge(self, plan, responses):
        return dict(example.judge(plan, responses), contract_version=MULTI_VERSION)

    def unexpected(self, *_):
        self.fail('Unauthorized or repeated semantic processing')

    def test_scoring_frozen_rubric_handoff_and_recovery(self):
        d = self.fresh()
        generated = d.generation_input()
        self.assertEqual(3, len(generated['curriculum']['units']))
        original_save = d.save

        def fail_projection(stage, *args):
            if stage == 'assessment':
                raise OSError('synthetic interruption')
            return original_save(stage, *args)

        d.save = fail_projection
        with self.assertRaises(OSError):
            d.freeze(self.plan)
        d = self.fresh()
        assessment = d.freeze(self.unexpected)
        self.assertEqual({'item_id', 'prompt'}, set(assessment['items'][0]))
        receipt = d.submit({**d.base, 'assessment_sha256': sha(encode(assessment)), 'answers': example.ANSWERS})
        original_save = d.save

        def fail_handoff(stage, *args):
            if stage == 'competency-evidence':
                raise OSError('synthetic interruption')
            return original_save(stage, *args)

        d.save = fail_handoff
        with self.assertRaises(OSError):
            d.complete(self.judge, receipt['artifact_sha256'])
        d = self.fresh()
        handoff = d.complete(self.unexpected, receipt['artifact_sha256'])
        result = d.read('result', 'result')
        self.assertEqual([2, 0, 1], [item['earned'] for item in result['items']])
        self.assertEqual((3, 6, 50.0, 'Básico'),
                         tuple(result[k] for k in ('earned', 'possible', 'percentage', 'classification')))
        evidence = d.read('competency-evidence', 'competency-evidence')
        self.assertEqual(self.scope['curriculum'], evidence['curriculum'])
        context = evidence['curriculum_context']
        curriculum = generated['curriculum']
        for field in ('assessments', 'unresolved_contradictions'):
            self.assertEqual(curriculum[field], context[field])
        for unit, preserved in zip(curriculum['units'], context['units']):
            self.assertEqual(unit['apparent_contradictions'], preserved['apparent_contradictions'])
            record = unit['validated_knowledge']
            self.assertEqual(record['raw_coverage_gaps'], preserved['raw_coverage_gaps'])
            self.assertEqual(record['raw_candidate']['limitations'], preserved['limitations'])
        self.assertEqual({'existing_handoff': handoff}, d.grading_input(receipt['artifact_sha256']))
        self.a02.registry['grants'][0]['operations'].remove('knowledge.reuse')
        with self.assertRaisesRegex(Rejected, 'E_OPERATION_DENIED'):
            self.fresh().complete(self.unexpected, receipt['artifact_sha256'])

    def test_rejects_bad_item_and_criterion_evidence(self):
        d = self.fresh()
        units, curriculum = d.context()
        for target in ('item', 'criterion'):
            for code, ref in (
                ('E_SUPPORT_UNIT', {'unit_sha256': '0'*64, 'quote': 'unknown'}),
                ('E_SUPPORT_UNIT', {'unit_sha256': units[2]['reference']['artifact_sha256'],
                                    'quote': units[2]['validated_knowledge']['raw_candidate']['text']}),
                ('E_UNSUPPORTED_ITEM', {'unit_sha256': units[0]['reference']['artifact_sha256'],
                                         'quote': units[1]['validated_knowledge']['raw_candidate']['text']}),
            ):
                plan = self.plan(self.assignment, units, curriculum)
                supported = plan['items'][0] if target == 'item' else plan['keys']['q1']['criteria'][0]
                supported['support'] = [ref]
                with self.subTest(target=target, code=code), self.assertRaisesRegex(Rejected, code):
                    d.freeze(lambda *_: plan)
        self.assertFalse((self.a02.root / d.path('answer-key')).exists())

    def test_scope_and_current_owner_checked_before_semantics(self):
        for field, update, error in (
            ('competency', {'section': 'Other'}, 'E_COMPETENCY_SCOPE'),
            ('binding', {'goal_id': 'practice-a'}, 'E_RESOURCE_OWNER'),
        ):
            wrong = deepcopy(self.assignment)
            wrong[field] = {**wrong[field], **update}
            with self.assertRaisesRegex(Rejected, 'E_SCOPE_AUTHORIZATION'):
                Diagnostic(self.a02.root, None, None, wrong, None, 'simulated-approval', self.scope)
            with self.assertRaisesRegex(Rejected, error):
                Diagnostic(self.a02.root, None, None, wrong, None, 'simulated-approval',
                           {**self.scope, field: wrong[field]})
        for operation in ('knowledge.reuse', 'learner.process', 'artifact.persist'):
            operations = self.a02.registry['grants'][0]['operations']
            operations.remove(operation)
            with self.assertRaisesRegex(Rejected, 'E_OPERATION_DENIED'):
                self.fresh().freeze(self.unexpected)
            operations.append(operation)
        self.a02.registry['goals'][0]['learner_id'] = 'synthetic-b'
        d = self.fresh()
        d.loader = self.unexpected
        with self.assertRaisesRegex(Rejected, 'E_GOAL_OWNER'):
            d.generation_input()

    def test_a02_rejects_conflicting_revisions_and_changed_inputs(self):
        d = self.fresh()
        self.inputs[1], self.inputs[2] = self.inputs[2], self.inputs[1]
        with self.assertRaisesRegex(Rejected, 'E_VALIDATED_DIGEST'):
            d.freeze(self.unexpected)
        self.a02.add_unit(0, revision=True)
        self.a02.auth['units'][2] = self.a02.refs[-1]
        self.inputs = [self.a02.inputs[0], self.a02.inputs[-2], self.a02.inputs[-1]]
        with self.assertRaisesRegex(Rejected, 'E_CONFLICTING_REVISION'):
            self.fresh().freeze(self.unexpected)

    def test_stop_if_a06_declines_or_no_objective_is_covered(self):
        d = self.fresh()
        with self.assertRaisesRegex(Rejected, 'E_INSUFFICIENT_COVERAGE'):
            d.freeze(lambda *_: None)
        self.assertFalse((self.a02.root / d.path('assessment')).exists())
        self.a02.auth['units'] = self.a02.auth['units'][:2]
        self.inputs = self.inputs[:2]
        self.publish(uncovered=True)
        with self.assertRaisesRegex(Rejected, 'E_INSUFFICIENT_COVERAGE'):
            self.fresh().freeze(self.unexpected)

    def test_cli_fresh_process_prepare_and_freeze(self):
        root = self.a02.root
        options = ['--workspace-root', str(root), '--principal', 'synthetic-operator',
                   '--evidence-status', 'simulated-approval']
        for name, value in (('registry', self.a02.registry), ('assignment', self.assignment),
                            ('scope-authorization', self.scope), ('upstream', self.inputs)):
            self.a02.helper.write(name + '.json', value)
            options += ['--' + name, str(root / (name + '.json'))]

        def run(command, payload=b'', *extra):
            process = subprocess.run([sys.executable, '-B', '-m', 'contracts.assessment.diagnostic',
                                      command, *options, *extra], input=payload, capture_output=True, timeout=20)
            self.assertEqual(0, process.returncode, process.stderr)
            return json.loads(process.stdout)

        context = run('prepare')
        plan = self.plan(context['assignment'], context['knowledge'], context['curriculum'])
        assessment = run('freeze', encode(plan))
        self.assertEqual({'existing_assessment': assessment}, run('prepare'))
        receipt = run('submit', encode({**self.fresh().base, 'assessment_sha256': sha(encode(assessment)),
                                        'answers': {'q1': example.ANSWERS['q1']}}))
        digest = ('--responses-sha256', receipt['artifact_sha256'])
        grading = run('grade-input', b'', *digest)
        handoff = run('complete', encode(self.judge(grading['keyset'], grading['responses'])), *digest)
        self.assertEqual({'existing_handoff': handoff}, run('grade-input', b'', *digest))
