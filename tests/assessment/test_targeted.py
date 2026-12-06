"""Bounded targeted profile; synthetic semantics never establish pedagogical validity."""
from copy import deepcopy
import unittest
import json
from jsonschema import ValidationError
import test_prospective as fixture
from contracts.assessment.diagnostic import validate
from contracts.assessment import prospective as P
from contracts.extraction.contract import Rejected, encode, sha


class TargetedTests(unittest.TestCase):
    def setUp(self):
        self.p = fixture.ProspectiveTests(); self.p.setUp(); self.addCleanup(self.p.doCleanups)
        self.f = self.p.f
        self.f.assignment.update(contract_version='0.5.0', assignment_id='A109-targeted', purpose='targeted-evidence')
        self.f.scope.update(assignment_id='A109-targeted', purpose='targeted-evidence')
        self.d = self.p.fresh()

    def generate(self, assignment, units, curriculum, counts=(1, 3)):
        value = self.f.plan(assignment, units, curriculum)
        value.update(contract_version='0.5.0', design=dict(
            rationale='Synthetic targeted application evidence; counts follow the objective and supported independent observations.',
            evidence_sufficient=True, criteria_independent=True))
        value['items'] = value['items'][:len(counts)]
        value['keys'] = {i['item_id']: value['keys'][i['item_id']] for i in value['items']}
        for item, count in zip(value['items'], counts):
            item['dimension'] = 'application'
            criteria = value['keys'][item['item_id']]['criteria']
            original = deepcopy(criteria)
            criteria[:] = [dict(deepcopy(original[n % 2]), criterion_id='c'+str(n)) for n in range(count)]
        return value

    def freeze(self, counts=(1, 3)):
        return self.d.freeze(lambda *args: self.generate(*args, counts=counts))

    def responses(self, assessment, answers):
        return dict(self.d.base, assessment_sha256=sha(encode(assessment)), answers=answers)

    def judge(self, keys, responses):
        return dict(contract_version='0.5.0', keyset_sha256=sha(encode(keys)),
                    responses_sha256=sha(encode(responses)), unambiguous=True,
                    items={iid: {c['criterion_id']: dict(met=True, quote=answer, rationale='Synthetic judgment')
                                 for c in keys['keys'][iid]['criteria']} for iid, answer in responses['answers'].items()})

    def test_variable_scores_missing_answers_recovery_and_exact_metric(self):
        assessment = self.freeze()
        plan_before = (self.d.root / self.p.h['plan']['artifact_path']).read_bytes()
        with self.assertRaises(FileNotFoundError): self.d.submit(self.responses(assessment, {}))
        receipt = self.d.freeze_membership(self.p.select)
        record = P.read(self.d)
        original_plan = json.loads(plan_before)
        self.assertEqual(original_plan['adaptation']['experiment']['metric'], record['metric'])
        self.assertEqual(4, receipt['denominator'])
        submitted = self.d.submit(self.responses(assessment, {'q1': 'synthetic answer'}))
        packet = self.d.grading_input(submitted['artifact_sha256'])
        self.assertEqual({'keyset', 'responses', 'keyset_sha256', 'responses_sha256'}, set(packet))
        handoff = self.d.complete(self.judge, submitted['artifact_sha256'])
        result = self.d.read('result', 'result')
        self.assertEqual((1, 4, 25.0), tuple(result[k] for k in ('earned', 'possible', 'percentage')))
        self.assertEqual([1, 3], [i['possible'] for i in result['items']])
        self.assertEqual('missing', result['items'][1]['status'])
        self.assertNotIn('classification', result)
        evidence = self.d.read('competency-evidence', 'competency-evidence')
        self.assertEqual('insufficient-evidence', evidence['mastery'])
        self.assertEqual('partial', evidence['coverage'])
        self.assertEqual('targeted-evidence', evidence['purpose'])
        fresh = self.p.fresh()
        self.assertEqual(handoff, fresh.complete(self.p.unexpected, submitted['artifact_sha256']))
        self.assertEqual(receipt, fresh.freeze_membership(self.p.unexpected))
        self.assertEqual(plan_before, (self.d.root / self.p.h['plan']['artifact_path']).read_bytes())

    def test_bounds_and_dimension_subset(self):
        units, curriculum = self.d.context()
        valid = self.generate(self.f.assignment, units, curriculum)
        self.d.check_keys(valid, units, curriculum)
        for mutate in [lambda v: v['items'].clear(),
                       lambda v: v['items'].extend([deepcopy(v['items'][0])]*5),
                       lambda v: v['keys']['q1']['criteria'].clear(),
                       lambda v: v['keys']['q1']['criteria'].extend([deepcopy(v['keys']['q1']['criteria'][0])]*4),
                       lambda v: v['design'].update(criteria_independent=False),
                       lambda v: v['design'].update(evidence_sufficient=False),
                       lambda v: v['items'][0].update(dimension='mastery')]:
            value = deepcopy(valid); mutate(value)
            with self.assertRaises((Rejected, ValidationError)): self.d.check_keys(value, units, curriculum)
        # Bounds are resource ceilings, not semantic sufficiency claims.
        maximum = self.generate(self.f.assignment, units, curriculum, counts=(4, 4, 4))
        for n in range(3, 6):
            item = dict(deepcopy(maximum['items'][0]), item_id='q'+str(n+1))
            maximum['items'].append(item)
            maximum['keys'][item['item_id']] = deepcopy(maximum['keys']['q1'])
        maximum['items'][0]['dimension'] = 'analysis'
        self.d.check_keys(maximum, units, curriculum)
        responses = self.responses(self.d.learner_view(maximum), {i['item_id']: 'answer' for i in maximum['items']})
        result = self.d.score(maximum, responses, self.judge(maximum, responses))
        validate(result, 'result')
        self.assertEqual((24, 24, 100), tuple(result[k] for k in ('earned', 'possible', 'percentage')))
        third = self.generate(self.f.assignment, units, curriculum, counts=(3,))
        responses = self.responses(self.d.learner_view(third), {'q1': 'answer'})
        grading = self.judge(third, responses)
        for cid in ('c1', 'c2'): grading['items']['q1'][cid]['met'] = False
        self.assertEqual(33.33, self.d.score(third, responses, grading)['percentage'])
        grading['items']['q1'].pop('c1')
        with self.assertRaisesRegex(Rejected, 'E_CRITERION_SET'): self.d.score(third, responses, grading)
        self.freeze((1,))

    def test_stop_support_duplicates_and_scope(self):
        with self.assertRaisesRegex(Rejected, 'E_INSUFFICIENT_COVERAGE'): self.d.freeze(lambda *_: None)
        with self.assertRaises(FileNotFoundError): self.d.read('answer-key', 'keyset')
        units, curriculum = self.d.context()
        for mutate in [lambda v: v['keys']['q2']['criteria'][0]['support'][0].update(quote='invented unsupported excerpt'),
                       lambda v: v['keys']['q2']['criteria'][1].update(criterion_id='c0'),
                       lambda v: v['items'][1].update(item_id='q1')]:
            value = self.generate(self.f.assignment, units, curriculum); mutate(value)
            with self.assertRaises(Rejected): self.d.check_keys(value, units, curriculum)
        self.f.scope.pop('purpose')
        with self.assertRaises(ValidationError): self.p.fresh()

    def test_late_membership_and_mutated_rubric(self):
        assessment = self.freeze()
        self.d.save('responses', self.responses(assessment, {}), 'responses')
        with self.assertRaisesRegex(Rejected, 'E_RETROSPECTIVE'): self.d.freeze_membership(self.p.unexpected)

    def test_historical_schema_rejects_variable_instrument(self):
        units, curriculum = self.d.context()
        value = self.generate(self.f.assignment, units, curriculum)
        value['contract_version'] = '0.4.0'; value.pop('design')
        with self.assertRaises(ValidationError): validate(value, 'keyset')
