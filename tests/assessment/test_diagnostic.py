"""Focused offline authorization, rubric, persistence and recovery regressions."""
from copy import deepcopy
import importlib.util
from pathlib import Path
import unittest
from jsonschema import ValidationError
from contracts.assessment.diagnostic import Diagnostic
from contracts.extraction.contract import Rejected, encode, sha

spec = importlib.util.spec_from_file_location('diagnostic_example', Path(__file__).with_name('example.py'))
example = importlib.util.module_from_spec(spec)
spec.loader.exec_module(example)


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.fixture, self.registry, self.assignment, self.loader = example.setup()
        self.addCleanup(self.fixture.doCleanups)
        self.d = self.fresh()

    def fresh(self):
        return Diagnostic(self.fixture.root, lambda: self.registry, 'synthetic-operator', self.assignment, self.loader, 'simulated-approval')

    def submit(self, answers=None):
        assessment = self.d.freeze(example.generate)
        responses = {**self.d.base, 'assessment_sha256': sha(encode(assessment)),
                     'answers': example.ANSWERS if answers is None else answers}
        return self.d.submit(responses)

    def test_native_cli_handoffs_and_replay(self):
        import subprocess
        import sys
        import json
        root = self.fixture.root
        self.fixture.write('identity.json', self.registry)
        self.fixture.write('diagnostic-assignment.json', self.assignment)
        # Reuse the exact upstream inputs already persisted by the curriculum fixture.
        upstream = {
            'extraction_assignment': json.loads((root / 'assignment.json').read_bytes()),
            'originals': json.loads((root / 'originals.json').read_bytes()),
            'review_authorization': self.fixture.review_auth,
            'review_sha256': self.loader()[0]['review']['review_sha256'],
            'data_class': example.fixtures.DATA_CLASS,
            'curriculum_authorization': self.loader()[1]['authorization'],
        }
        self.fixture.write('upstream.json', upstream)
        def invoke(command, draft=None, digest=None, fail=False):
            args = [sys.executable, '-B', '-m', 'contracts.assessment.diagnostic', command,
                    '--workspace-root', str(root), '--registry', str(root / 'identity.json'),
                    '--principal', 'synthetic-operator', '--assignment', str(root / 'diagnostic-assignment.json'),
                    '--upstream', str(root / 'upstream.json'), '--evidence-status', 'simulated-approval']
            if digest:
                args += ['--responses-sha256', digest]
            run = subprocess.run(args, input=encode(draft or {}), capture_output=True,
                                 cwd=example.ROOT, timeout=15)
            if fail:
                self.assertEqual(1, run.returncode)
                self.assertEqual(b'', run.stdout)
                return run.stderr
            self.assertEqual(0, run.returncode, run.stderr)
            return json.loads(run.stdout)
        generation = invoke('prepare')
        plan = example.generate(generation['assignment'], generation['knowledge'], generation['curriculum'])
        assessment = invoke('freeze', plan)
        self.assertEqual({'existing_assessment': assessment}, invoke('prepare'))
        changed = deepcopy(plan)
        changed['keys']['q1']['expected_answer'] = 'Attempted replacement'
        self.assertIn(b'E_PUBLICATION_COLLISION', invoke('freeze', changed, fail=True))
        responses = {**self.d.base, 'assessment_sha256': sha(encode(assessment)), 'answers': example.ANSWERS}
        receipt = invoke('submit', responses)
        grading_input = invoke('grade-input', digest=receipt['artifact_sha256'])
        grading = example.judge(grading_input['keyset'], grading_input['responses'])
        handoff = invoke('complete', grading, receipt['artifact_sha256'])
        self.assertEqual({'existing_handoff': handoff}, invoke('grade-input', digest=receipt['artifact_sha256']))
        self.assertEqual(handoff, invoke('complete', {}, receipt['artifact_sha256']))
        self.registry['grants'][0]['state'] = 'revoked'
        self.fixture.write('identity.json', self.registry)
        self.assertIn(b'E_BINDING_INACTIVE', invoke('prepare', fail=True))

    def test_recover_after_key_before_learner_projection(self):
        original_save = self.d.save
        def fail(stage, *args):
            if stage == 'assessment':
                raise OSError('synthetic interruption')
            return original_save(stage, *args)
        self.d.save = fail
        with self.assertRaises(OSError):
            self.d.freeze(example.generate)
        self.assertIn('existing_assessment', self.fresh().generation_input())

    def test_scoring_and_handoff(self):
        receipt = self.submit()
        handoff = self.d.complete(example.judge, receipt['artifact_sha256'])
        result = self.d.read('result', 'result')
        self.assertEqual([2, 0, 1], [i['earned'] for i in result['items']])
        self.assertEqual((3, 6, 50.0, 'Básico'), tuple(result[k] for k in ('earned', 'possible', 'percentage', 'classification')))
        evidence = self.d.read('competency-evidence', 'competency-evidence')
        self.assertEqual('insufficient-evidence', evidence['mastery'])
        self.assertEqual('not-assessed', evidence['retention'])
        self.assertEqual('partial', evidence['coverage'])
        self.assertIn('synthesis', ' '.join(evidence['gaps']))
        self.assertEqual('AssessmentCompleted', handoff['event'])
        self.assertEqual(self.assignment['binding'], handoff['binding'])
        self.assertEqual('simulated-approval', evidence['evidence_status'])

    def test_missing_answers_are_zero_with_fixed_denominator(self):
        receipt = self.submit({'q1': example.ANSWERS['q1']})
        self.d.complete(example.judge, receipt['artifact_sha256'])
        result = self.d.read('result', 'result')
        self.assertEqual((2, 6), (result['earned'], result['possible']))
        self.assertEqual(['answered', 'missing', 'missing'], [i['status'] for i in result['items']])

    def test_no_answers(self):
        receipt = self.submit({})
        self.d.complete(example.judge, receipt['artifact_sha256'])
        self.assertEqual(0, self.d.read('result', 'result')['earned'])

    def test_authorization_precedes_context_access(self):
        self.registry['grants'][0]['state'] = 'revoked'
        self.d.loader = lambda: self.fail('Unauthorized read')
        with self.assertRaises(Rejected):
            self.d.freeze(lambda *_: self.fail('Unauthorized semantics'))
        self.assertFalse((self.fixture.root / 'artifacts/assessment').exists())

    def test_revocation_before_semantics_and_persistence(self):
        for operation in ('learner.process', 'artifact.persist'):
            with self.subTest(operation=operation):
                self.registry['grants'][0]['operations'].remove(operation)
                with self.assertRaises(Rejected):
                    self.d.freeze(lambda *_: self.fail('Unexpected semantics'))
                self.registry['grants'][0]['operations'].append(operation)
        def revoke(*args):
            plan = example.generate(*args)
            self.registry['grants'][0]['state'] = 'revoked'
            return plan
        with self.assertRaises(Rejected):
            self.d.freeze(revoke)
        self.assertFalse((self.fixture.root / self.d.path('answer-key')).exists())

    def test_bindings_goal_permissions_and_evidence_status(self):
        for field, value in (('learner_id', 'synthetic-b'), ('goal_id', 'practice-a')):
            wrong = deepcopy(self.assignment)
            wrong['binding'][field] = value
            with self.assertRaises(ValidationError):
                Diagnostic(self.fixture.root, lambda: self.registry, 'synthetic-operator', wrong, self.loader, 'simulated-approval')
        self.registry['goals'][0]['learner_id'] = 'synthetic-b'
        with self.assertRaisesRegex(Rejected, 'E_GOAL_OWNER'):
            self.d.context()
        with self.assertRaisesRegex(Rejected, 'E_EVIDENCE_STATUS'):
            Diagnostic(self.fixture.root, lambda: self.registry, 'synthetic-operator', self.assignment, self.loader, 'runtime-validated')

    def test_unsupported_ambiguous_and_unknown_objectives(self):
        for mutation, error in [
            (lambda p: p['items'][0].update(objective_id='synthesis'), Rejected),
            (lambda p: p['items'][0].update(objective_id='outside'), Rejected),
            (lambda p: p['items'][0].update(support='Unvalidated cloud feature'), Rejected),
            (lambda p: p['keys']['q1']['criteria'][0].update(support='Unvalidated criterion'), Rejected),
            (lambda p: p['items'][0].update(unambiguous=False), ValidationError),
            (lambda p: p['items'][0].update(dimension='application'), Rejected),
        ]:
            def generate(*args):
                plan = example.generate(*args)
                mutation(plan)
                return plan
            with self.subTest(mutation=mutation), self.assertRaises(error):
                self.d.freeze(generate)
        self.assertFalse((self.fixture.root / self.d.path('answer-key')).exists())

    def test_key_separation_and_freeze_before_submission(self):
        with self.assertRaises(FileNotFoundError):
            self.d.submit({**self.d.base, 'assessment_sha256': '0'*64, 'answers': {}})
        assessment = self.d.freeze(example.generate)
        self.assertEqual({'item_id', 'prompt'}, set(assessment['items'][0]))
        for secret in ('expected_answer', 'criteria', 'support', 'requirement'):
            self.assertNotIn(secret, encode(assessment).decode())
        wrong = {**self.d.base, 'assessment_sha256': sha(encode(assessment)), 'answers': {'q4': 'text'}}
        with self.assertRaisesRegex(Rejected, 'E_UNKNOWN_ANSWER'):
            self.d.submit(wrong)
        wrong['answers'] = {}
        wrong['binding'] = {**wrong['binding'], 'goal_id': 'practice-a'}
        with self.assertRaises(ValidationError):
            self.d.submit(wrong)

    def test_grading_structure_and_fabricated_evidence(self):
        receipt = self.submit()
        for mutation, error in [
            (lambda g: g.update(unambiguous=False), ValidationError),
            (lambda g: g.update(keyset_sha256='0'*64), Rejected),
            (lambda g: g['items']['q1']['c1'].update(quote='fabricated'), Rejected),
            (lambda g: g['items']['q1']['c1'].update(quote=''), Rejected),
            (lambda g: g['items'].pop('q3'), Rejected),
            (lambda g: g['items']['q1'].pop('c1'), Rejected),
            (lambda g: g['items']['q1']['c1'].update(met=2), ValidationError),
        ]:
            def judge(*args):
                grading = example.judge(*args)
                mutation(grading)
                return grading
            with self.subTest(mutation=mutation), self.assertRaises(error):
                self.d.complete(judge, receipt['artifact_sha256'])
        self.assertFalse((self.fixture.root / self.d.path('result')).exists())

    def test_safe_replay_and_recovery_after_result_before_evidence(self):
        receipt = self.submit()
        original_save = self.d.save
        def fail(stage, *args):
            if stage == 'competency-evidence':
                raise OSError('synthetic interruption')
            return original_save(stage, *args)
        self.d.save = fail
        with self.assertRaises(OSError):
            self.d.complete(example.judge, receipt['artifact_sha256'])
        fresh = self.fresh()
        no_call = lambda *_: self.fail('Replay must not repeat semantics')
        handoff = fresh.complete(no_call, receipt['artifact_sha256'])
        before = {p: p.read_bytes() for p in (self.fixture.root / 'artifacts').rglob('*.json')}
        fresh.freeze(no_call)
        self.assertEqual(handoff, fresh.complete(no_call, receipt['artifact_sha256']))
        self.assertEqual(before, {p: p.read_bytes() for p in before})
        responses = fresh.read('responses', 'responses')
        responses['answers']['q1'] = 'Changed response'
        with self.assertRaisesRegex(Rejected, 'E_PUBLICATION_COLLISION'):
            fresh.submit(responses)

    def test_integrity_of_context_key_response_and_result(self):
        receipt = self.submit()
        key_path = self.fixture.root / self.d.path('answer-key')
        original = key_path.read_bytes()
        key = self.d.read('answer-key', 'keyset')
        key['keys']['q1']['expected_answer'] = 'Altered answer'
        key_path.write_bytes(encode(key))
        with self.assertRaisesRegex(Rejected, 'E_ASSESSMENT_INTEGRITY'):
            self.d.complete(example.judge, receipt['artifact_sha256'])
        key_path.write_bytes(original)
        with self.assertRaisesRegex(Rejected, 'E_RESPONSE_DIGEST'):
            self.d.complete(example.judge, '0'*64)
        self.d.complete(example.judge, receipt['artifact_sha256'])
        result = self.d.read('result', 'result')
        result['earned'] = 6
        (self.fixture.root / self.d.path('result')).write_bytes(encode(result))
        with self.assertRaisesRegex(Rejected, 'E_RESULT_INTEGRITY'):
            self.fresh().complete(example.judge, receipt['artifact_sha256'])
        reference = self.assignment['knowledge']
        path = self.fixture.root / reference['artifact_path']
        record = path.read_bytes()
        path.write_bytes(record.replace(b'transcript', b'fake-text'))
        with self.assertRaises(Rejected):
            self.d.context()

    def test_revoked_after_judgment_blocks_publication(self):
        receipt = self.submit()
        def judge(*args):
            result = example.judge(*args)
            self.registry['grants'][0]['state'] = 'revoked'
            return result
        with self.assertRaises(Rejected):
            self.d.complete(judge, receipt['artifact_sha256'])
        self.assertFalse((self.fixture.root / self.d.path('result')).exists())


if __name__ == '__main__':
    unittest.main()
