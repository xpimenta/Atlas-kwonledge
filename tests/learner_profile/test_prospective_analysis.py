"""Synthetic offline controls, including Action 113 numerical/validity separation."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from jsonschema import ValidationError, Draft202012Validator
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'assessment'))
import test_targeted
from contracts.learner_profile import prospective as A
from contracts.curriculum import publication
from contracts.extraction.contract import Rejected, encode, sha


class ProspectiveAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.t = test_targeted.TargetedTests(); self.t.setUp(); self.addCleanup(self.t.doCleanups)
        self.d = self.t.d
        self.assessment = self.t.freeze((1,))
        self.frozen = self.d.freeze_membership(self.t.p.select)
        submitted = self.d.submit(self.t.responses(self.assessment, {'q1':'synthetic delegated learner'}))
        self.handoff = self.d.complete(self.t.judge, submitted['artifact_sha256'])
        self.calls = 0
        self.procedure = None

    def store(self, value):
        data = encode(value); path = 'artifacts/procedure-'+sha(data)+'.json'
        publication.persist(self.d.root, path, data)
        return dict(artifact_path=path, artifact_sha256=sha(data))

    def analyze(self, packet):
        self.calls += 1
        self.assertNotIn('$ref', json.dumps(packet['output_schema']))
        self.assertNotIn('"keys":', json.dumps(packet))
        self.assertEqual('0.2.0', packet['data']['previous']['contract_version'])
        claim = dict(text='Synthetic performance; learning effect unknown', support=[dict(artifact='result', pointer='/items/0')])
        value = {k:[deepcopy(claim)] for k in ('observed_performance','hypothesis_support','hypothesis_challenges','limitations','evidence_required')}
        value['hypothesis_disposition'] = 'inconclusive'
        Draft202012Validator(packet['output_schema']).validate(value)
        return value

    def run_analysis(self, callback=None):
        return A.complete(self.d, self.handoff, self.frozen, self.procedure, callback or self.analyze)

    def record(self, handoff):
        return json.loads(publication.read_published(self.d.root, handoff['profile']['artifact_path']))

    def procedural(self, status='reported'):
        sources, _, _, _, _ = A.verify(self.d, self.handoff, self.frozen, None)
        return dict(binding=self.handoff['binding'],authorization_id='separately-authorized',source='caller-attested',
                    references={k:sources[k] for k in ('plan','membership','result','competency_evidence')},
                    checks={k:dict(status=status,evidence=[self.handoff['result']]) for k in A.SCHEMA['$defs']['procedural_evidence']['properties']['checks']['properties']},
                    limitations=['Synthetic delegated response; independence and prior expectations not demonstrated.'])

    def test_action113_threshold_without_validity_and_preservation(self):
        self.procedure = self.store(self.procedural())
        before = {p:p.read_bytes() for p in self.d.root.rglob('*.json')}
        h = self.run_analysis(); r = self.record(h)
        self.assertEqual((1,1,1.0,True), tuple(r['metric'][k] for k in ('numerator','denominator','value','threshold_reached')))
        self.assertEqual('unevaluable', r['experiment']['status'])
        self.assertEqual('not-established', r['experiment']['validity'])
        self.assertEqual('inconclusive', r['analysis']['hypothesis_disposition'])
        self.assertEqual(h, self.run_analysis()); self.assertEqual(1,self.calls)
        for path,data in before.items(): self.assertEqual(data,path.read_bytes())

    def test_missing_procedure_preserves_unevaluable(self):
        self.assertEqual('unevaluable', self.record(self.run_analysis())['experiment']['status'])

    def test_reported_or_unknown_checks_never_establish_evaluability(self):
        for status in ('reported','unknown','absent','violated'):
            self.procedure=self.store(self.procedural(status))
            self.assertEqual('unevaluable',self.record(self.run_analysis())['experiment']['status'])

    def test_attestations_do_not_establish_effectiveness(self):
        self.procedure=self.store(self.procedural('verified'))
        e=self.record(self.run_analysis())['experiment']
        self.assertEqual('procedurally-evaluable',e['status'])
        self.assertEqual('not-established',e['learning_effectiveness'])
        self.assertEqual('not-established',e['causal_effect'])

    def test_empty_verified_evidence_is_unevaluable(self):
        p=self.procedural('verified');p['checks']['grading_blindness']['evidence']=[]
        self.procedure=self.store(p)
        self.assertEqual(['grading_blindness'],self.record(self.run_analysis())['experiment']['unmet_requirements'])

    def test_bad_procedure_binding(self):
        p=self.procedural();p['references']['plan']['artifact_sha256']='0'*64
        self.procedure=self.store(p)
        with self.assertRaises(Rejected):self.run_analysis()
        self.assertEqual(0,self.calls)

    def test_bad_digests_and_receipt(self):
        self.frozen['denominator']=9
        with self.assertRaises(Rejected):self.run_analysis()
        self.assertEqual(0,self.calls)

    def test_revocation(self):
        self.d.registry()['grants'][0]['state']='revoked'
        with self.assertRaises(Rejected):self.run_analysis()
        self.assertEqual(0,self.calls)

    def test_semantic_cannot_change_metric(self):
        def mutate(p):
            p['data']['metric']['numerator']=99;p['experiment']['validity']='valid'
            return self.analyze(p)
        r=self.record(self.run_analysis(mutate))
        self.assertEqual(1,r['metric']['numerator']);self.assertEqual('not-established',r['experiment']['validity'])

    def test_no_retry_or_invalid_support(self):
        def invalid(p):
            a=self.analyze(p);a['limitations'][0]['support'][0]['pointer']='/missing';return a
        with self.assertRaises(Rejected):self.run_analysis(invalid)
        self.assertEqual(1,self.calls)

    def test_unevaluable_cannot_support_hypothesis(self):
        def invalid(p):
            a=self.analyze(p);a['hypothesis_disposition']='supported-with-limitations';return a
        with self.assertRaises(Rejected):self.run_analysis(invalid)
        self.assertEqual(1,self.calls)

    def test_lost_ack_recovers_without_semantics(self):
        original=publication.persist
        def fail(root,path,data):
            r=original(root,path,data)
            if path.startswith('artifacts/learner-profile/0.3.0/'):raise OSError('lost ack')
            return r
        with patch.object(publication,'persist',fail),self.assertRaises(OSError):self.run_analysis()
        self.run_analysis();self.assertEqual(1,self.calls)

    def test_changed_evidence_during_turn(self):
        def mutate(p):
            a=self.analyze(p)
            (self.d.root/self.frozen['membership']['artifact_path']).write_bytes(b'{}')
            return a
        with self.assertRaises((Rejected,ValidationError)):self.run_analysis(mutate)
        self.assertEqual(1,self.calls)

    def new_assessment(self, counts, answers, select):
        self.t.f.assignment['assignment_id']='A114-extra'
        self.t.f.scope['assignment_id']='A114-extra'
        self.d=self.t.p.fresh(); self.t.d=self.d
        assessment=self.t.freeze(counts)
        self.frozen=self.d.freeze_membership(select)
        r=self.d.submit(self.t.responses(assessment,answers))
        self.handoff=self.d.complete(self.t.judge,r['artifact_sha256'])

    def test_missing_response_counts_in_frozen_denominator(self):
        self.new_assessment((1,3),{'q1':'synthetic'},self.t.p.select)
        metric=self.record(self.run_analysis())['metric']
        self.assertEqual((1,4,0.25),tuple(metric[k] for k in ('numerator','denominator','value')))

    def test_only_applicable_criteria_count(self):
        def select(*args):
            rows=self.t.p.select(*args)
            for i,row in enumerate(rows):row['included']=i==0
            return rows
        self.new_assessment((1,3),{'q1':'synthetic'},select)
        r=self.record(self.run_analysis())
        self.assertEqual(1,r['metric']['denominator'])
        self.assertEqual(1,r['metric']['numerator'])
        self.assertEqual(4,self.d.read('result','result')['possible'])

    def test_corrupted_output_blocks_recovery(self):
        h=self.run_analysis()
        (self.d.root/h['profile']['artifact_path']).write_bytes(b'{}')
        with self.assertRaises(ValidationError):self.run_analysis()
        self.assertEqual(1,self.calls)


class MetricArithmeticTests(unittest.TestCase):
    def test_exact_operator_comparisons_and_missing(self):
        selected=dict(metric=dict(objective_id='o',threshold=0.5,comparison_operator='>='),denominator=2,
                      members=[dict(item_id='q',criterion_id='a'),dict(item_id='missing',criterion_id='b')])
        result=dict(items=[dict(item_id='q',objective_id='o',status='answered',judgments={'a':dict(met=True)}),
                           dict(item_id='missing',objective_id='o',status='missing',judgments={})])
        for operator,expected in [('>=',True),('>',False),('==',True),('<=',True),('<',False)]:
            selected['metric']['comparison_operator']=operator
            self.assertEqual(expected,A.calculate(selected,result)['threshold_reached'])
        selected['metric'].update(threshold=0.3333333333333333,comparison_operator='>')
        selected['denominator']=3
        selected['members'].append(dict(item_id='missing',criterion_id='c'))
        self.assertTrue(A.calculate(selected,result)['threshold_reached'])
