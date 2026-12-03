"""Action 077: deterministic scope tests. All semantic content/approval is simulated."""
from copy import deepcopy
import json
import unittest
from jsonschema import ValidationError
from contracts.assessment.diagnostic import Diagnostic, validate
from contracts.extraction.contract import Rejected, encode, sha
from test_diagnostic import example


class ScopeBindingTests(unittest.TestCase):
    def setUp(self):
        self.fixture, self.registry, self.assignment, self.loader = example.setup()
        self.addCleanup(self.fixture.doCleanups)
        self.context = deepcopy(self.loader())
        self.assignment['contract_version'] = '0.2.0'
        self.assignment['assignment_id'] = 'A077-SCOPE-001'
        self.assignment['curriculum_authorization'] = deepcopy(self.context[1]['authorization'])
        self.assignment['competency'] = deepcopy(self.context[1]['authorization']['competency'])
        self.authorize()

    def authorize(self):
        fields = ('assignment_id', 'binding', 'competency', 'knowledge', 'curriculum',
                  'curriculum_authorization', 'public_knowledge')
        self.auth = {k: deepcopy(self.assignment[k]) for k in fields if k in self.assignment}

    def fresh(self, loader=None):
        return Diagnostic(self.fixture.root, lambda: self.registry, 'synthetic-operator', self.assignment,
                          loader or (lambda: deepcopy(self.context)), 'simulated-approval', self.auth)

    def generate(self, assignment, knowledge, curriculum):
        plan = example.generate(assignment, knowledge, curriculum)
        plan['contract_version'] = assignment['contract_version']
        objective = next(iter(assignment['curriculum_authorization']['objectives']))
        for item in plan['items']:
            item['objective_id'] = objective
        return plan

    def rebind_context(self):
        k, c, kr, cr = self.context
        kr['artifact_sha256'] = sha(encode(k))
        c['authorization']['validated_sha256'] = kr['artifact_sha256']
        cr['artifact_sha256'] = sha(encode(c))
        self.assignment.update(knowledge={key: kr[key] for key in ('artifact_path', 'artifact_sha256')},
                               curriculum={key: cr[key] for key in ('artifact_path', 'artifact_sha256')},
                               curriculum_authorization=deepcopy(c['authorization']),
                               competency=deepcopy(c['authorization']['competency']))

    def public_image_context(self):
        # Controlled context-loader double, NOT Action 071 artifacts or a native approval.
        self.registry = json.loads((example.ROOT / 'agents/a06-independent-assessor/skills/'
                                   'diagnose-competency/examples/image-goal-registry.json').read_text())
        self.assignment['binding']['goal_id'] = 'ai901-image-a'
        k, c, _, _ = self.context
        k['data_class'] = 'authorized-public'
        k['scope']['scope'] = 'AI-901 / image classification / controlled software fixture'
        k['scope']['learning_objective'] = 'Identify image classification in this software fixture.'
        c['authorization']['scope'] = deepcopy(k['scope'])
        c['authorization']['competency']['section'] = 'Image classification / software fixture'
        c['authorization']['objectives'] = {'image-classification': {
            'statement': 'Identify image classification in the controlled fixture.', 'prerequisites': []}}
        c['assessments'] = {'image-classification': {'contribution': 'Controlled test contribution.',
                                                  'gap': 'No empirical coverage established.'}}
        k['raw_candidate']['text'] = 'Controlled image classification test support; no runtime validation.'
        self.rebind_context()
        self.assignment['public_knowledge'] = {
            'contract_version': '0.1.0', 'visibility': 'public', 'status': 'validated',
            'reuse_authorized': True, 'provenance': 'controlled-public-test-reference',
            'artifact_sha256': self.assignment['knowledge']['artifact_sha256'],
            'applicable_goal_ids': ['ai901-image-a']}
        self.authorize()

    def test_compatible_speech_revision_reuses_scoring_and_recovery(self):
        d = self.fresh(loader=self.loader)  # Actual historical A02 fixture lineage.
        assessment = d.freeze(self.generate)
        responses = {**d.base, 'assessment_sha256': sha(encode(assessment)), 'answers': example.ANSWERS}
        receipt = d.submit(responses)
        def judge(*args):
            grading = example.judge(*args)
            grading['contract_version'] = '0.2.0'
            return grading
        handoff = d.complete(judge, receipt['artifact_sha256'])
        self.assertEqual(3, d.read('result', 'result')['earned'])
        self.assertEqual(handoff, self.fresh(loader=self.loader).complete(
            lambda *_: self.fail('Repeated semantics'), receipt['artifact_sha256']))
        self.assertIn('/0.2.0/', d.path('result'))

    def test_missing_or_changed_trusted_authorization_fails_before_read(self):
        with self.assertRaises(ValidationError):
            Diagnostic(self.fixture.root, lambda: self.registry, 'synthetic-operator', self.assignment,
                       lambda: self.fail('read'), 'simulated-approval')
        for mutate in (
            lambda a: a['binding'].update(goal_id='practice-a'),
            lambda a: a['binding'].update(learner_id='synthetic-b'),
            lambda a: a['competency'].update(section='Other competency'),
            lambda a: a['knowledge'].update(artifact_sha256='0'*64),
            lambda a: a['curriculum'].update(artifact_path='other-goal/map.json'),
            lambda a: a.update(assignment_id='other-assignment'),
            lambda a: a['curriculum_authorization']['objectives'].update(outside={
                'statement': 'Unauthorized objective', 'prerequisites': []}),
        ):
            original = deepcopy(self.assignment)
            mutate(self.assignment)
            with self.assertRaisesRegex(Rejected, 'E_SCOPE_AUTHORIZATION'):
                self.fresh(lambda: self.fail('read'))
            self.assignment = original

    def test_context_mismatch_fails_before_semantics(self):
        for mutate, code in (
            (lambda: self.assignment['competency'].update(section='Incompatible'), 'E_COMPETENCY_SCOPE'),
            (lambda: self.context[1]['authorization']['competency'].update(section='Incompatible'), 'E_CURRICULUM_AUTHORIZATION'),
            (lambda: self.context[1]['assessments'].update(outside={'contribution': 'Unauthorized', 'gap': 'Gap'}), 'E_OBJECTIVE_SET'),
            (lambda: self.context[1].update(validated_path='cross-goal/knowledge.json'), 'E_CONTEXT_BINDING'),
            (lambda: self.context[0]['scope'].update(scope='Incompatible knowledge'), 'E_CURRICULUM_SCOPE'),
        ):
            context, assignment = deepcopy(self.context), deepcopy(self.assignment)
            mutate()
            self.authorize()
            with self.assertRaisesRegex(Rejected, code):
                self.fresh().freeze(lambda *_: self.fail('semantics'))
            self.context, self.assignment = context, assignment
        self.assertFalse((self.fixture.root / 'artifacts/assessment').exists())

    def test_goal_ownership_and_revoked_goal_precede_read(self):
        self.public_image_context()
        for field, value, code in (('learner_id', 'synthetic-b', 'E_GOAL_OWNER'),
                                   ('state', 'revoked', 'E_BINDING_INACTIVE')):
            original = deepcopy(self.registry['goals'][0])
            self.registry['goals'][0][field] = value
            with self.assertRaisesRegex(Rejected, code):
                self.fresh(lambda: self.fail('read')).generation_input()
            self.registry['goals'][0] = original

    def test_public_reuse_keeps_original_provenance_and_synthetic_assessment(self):
        self.public_image_context()
        original = deepcopy(self.context)
        d = self.fresh()
        generation = d.generation_input()
        self.assertEqual('authorized-public', generation['knowledge']['data_class'])
        self.assertEqual('authorized-synthetic', generation['assignment']['data_class'])
        self.assertEqual(original, self.context)
        self.assertEqual(self.assignment, d.read('assignment', 'assignment'))
        # Native content sufficiency is not inferred by deterministic preparation.
        self.assertNotIn('items', generation)

    def test_public_reuse_requires_permission_applicability_and_exact_hash(self):
        self.public_image_context()
        for field, value, code in (('applicable_goal_ids', ['ai901-a'], 'E_KNOWLEDGE_SCOPE'),
                                   ('artifact_sha256', '0'*64, 'E_PUBLIC_KNOWLEDGE_BINDING')):
            original = deepcopy(self.assignment['public_knowledge'])
            self.assignment['public_knowledge'][field] = value
            self.authorize()
            with self.assertRaisesRegex(Rejected, code):
                self.fresh(lambda: self.fail('read')).generation_input()
            self.assignment['public_knowledge'] = original
        self.authorize()
        self.registry['grants'][0]['operations'].remove('knowledge.reuse')
        with self.assertRaisesRegex(Rejected, 'E_OPERATION_DENIED'):
            self.fresh(lambda: self.fail('read')).generation_input()

    def test_public_data_cannot_bypass_reuse_or_be_relabelled_synthetic(self):
        self.public_image_context()
        del self.assignment['public_knowledge']
        self.authorize()
        with self.assertRaisesRegex(Rejected, 'E_PUBLIC_REUSE_REQUIRED'):
            self.fresh().generation_input()
        self.public_image_context()
        self.context[0]['data_class'] = 'authorized-synthetic'
        self.rebind_context()
        self.assignment['public_knowledge']['artifact_sha256'] = self.assignment['knowledge']['artifact_sha256']
        self.authorize()
        with self.assertRaisesRegex(Rejected, 'E_PUBLIC_KNOWLEDGE_CLASS'):
            self.fresh().generation_input()

    def test_public_reuse_rechecked_after_loader_and_on_recovery(self):
        self.public_image_context()
        def loader():
            self.registry['grants'][0]['operations'].remove('knowledge.reuse')
            return deepcopy(self.context)
        with self.assertRaisesRegex(Rejected, 'E_OPERATION_DENIED'):
            self.fresh(loader).freeze(lambda *_: self.fail('semantics'))
        self.registry['grants'][0]['operations'].append('knowledge.reuse')
        self.fresh().generation_input()
        self.registry['grants'][0]['operations'].remove('knowledge.reuse')
        with self.assertRaisesRegex(Rejected, 'E_OPERATION_DENIED'):
            self.fresh().read('assignment', 'assignment')

    def test_item_cannot_claim_unauthorized_objective(self):
        d = self.fresh()
        def generate(*args):
            plan = self.generate(*args)
            plan['items'][0]['objective_id'] = 'outside'
            return plan
        with self.assertRaisesRegex(Rejected, 'E_UNAUTHORIZED_OBJECTIVE'):
            d.freeze(generate)
        self.assertFalse((self.fixture.root / d.path('answer-key')).exists())

    def test_identity_version_and_safe_paths(self):
        for malformed in (None, [], 'invalid'):
            with self.assertRaises(ValidationError):
                validate(malformed, 'assignment')
        self.assignment['binding']['learner_id'] = '../other'
        with self.assertRaises(ValidationError):
            validate(self.assignment, 'assignment')
        self.assignment['binding']['learner_id'] = 'synthetic-a'
        self.assignment['binding']['contract_version'] = '0.2.0'
        with self.assertRaises(ValidationError):
            validate(self.assignment, 'assignment')

    def test_native_cli_public_context_and_explicit_scope_authorization(self):
        import subprocess
        import sys
        from unittest.mock import patch
        # A second full A02 software fixture under public data class, still simulated.
        patcher = patch.object(example.fixtures, 'DATA_CLASS', 'authorized-public')
        patcher.start()
        self.addCleanup(patcher.stop)
        fixture, registry, assignment, loader = example.setup()
        self.addCleanup(fixture.doCleanups)
        assignment.update(contract_version='0.2.0', assignment_id='A077-CLI-001',
                          competency=deepcopy(loader()[1]['authorization']['competency']),
                          curriculum_authorization=deepcopy(loader()[1]['authorization']),
                          public_knowledge={
                              'contract_version': '0.1.0', 'visibility': 'public', 'status': 'validated',
                              'reuse_authorized': True, 'provenance': 'controlled-public-cli-fixture',
                              'artifact_sha256': assignment['knowledge']['artifact_sha256'],
                              'applicable_goal_ids': ['ai901-a']})
        fields = self.auth.keys() | {'public_knowledge'}
        auth = {k: assignment[k] for k in fields}
        upstream = {
            'extraction_assignment': json.loads((fixture.root / 'assignment.json').read_bytes()),
            'originals': json.loads((fixture.root / 'originals.json').read_bytes()),
            'review_authorization': fixture.review_auth,
            'review_sha256': loader()[0]['review']['review_sha256'],
            'data_class': 'authorized-public', 'curriculum_authorization': loader()[1]['authorization']}
        for path, value in (('identity.json', registry), ('diagnostic.json', assignment),
                            ('scope.json', auth), ('upstream.json', upstream)):
            fixture.write(path, value)
        args = [sys.executable, '-B', '-m', 'contracts.assessment.diagnostic', 'prepare',
                '--workspace-root', str(fixture.root), '--registry', str(fixture.root / 'identity.json'),
                '--principal', 'synthetic-operator', '--assignment', str(fixture.root / 'diagnostic.json'),
                '--upstream', str(fixture.root / 'upstream.json'), '--evidence-status', 'simulated-approval']
        run = subprocess.run(args, capture_output=True, cwd=example.ROOT, timeout=15)
        self.assertEqual(1, run.returncode)
        self.assertEqual(b'', run.stdout)
        self.assertIn(b'E_SCHEMA', run.stderr)
        run = subprocess.run(args + ['--scope-authorization', str(fixture.root / 'scope.json')],
                             capture_output=True, cwd=example.ROOT, timeout=15)
        self.assertEqual(0, run.returncode, run.stderr)
        prepared = json.loads(run.stdout)
        self.assertEqual('authorized-public', prepared['knowledge']['data_class'])
        self.assertEqual('authorized-synthetic', prepared['assignment']['data_class'])
        self.assertEqual('simulated-approval', prepared['assignment']['evidence_status'])
        self.assertEqual(loader()[0], prepared['knowledge'])


if __name__ == '__main__':
    unittest.main()
