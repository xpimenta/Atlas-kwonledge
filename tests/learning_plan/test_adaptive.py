"""Synthetic A04 adaptation; no runtime or pedagogical effectiveness claims."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from jsonschema import ValidationError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'learner_profile'))
import test_longitudinal
from contracts.learning_plan import adaptive as A
from contracts.curriculum import publication
from contracts.extraction.contract import Rejected


class AdaptiveTests(unittest.TestCase):
    def setUp(self):
        self.t=test_longitudinal.LongitudinalTests();self.t.setUp();self.addCleanup(self.t.doCleanups)
        self.source=self.t.run_analysis();self.calls=0
        self.authority=dict(authorization_id='synthetic-adaptation',binding=self.source['binding'],allowed_decisions=['maintain','adjust','replace','defer'],intervention_allowed=True,minutes=15)

    def generate(self,context,authority):
        self.calls+=1
        self.assertEqual('unevaluable',context['profile']['experiment']['status'])
        self.assertEqual('inconclusive',context['profile']['analysis']['hypothesis_updates'][0]['disposition'])
        claim=dict(text='Synthetic uncertainty; no inference of effectiveness',support=[dict(artifact='profile',pointer='/analysis/comparability')])
        priorities=deepcopy(context['previous']['draft']['objectives'])
        for p in priorities:p['rationale']=deepcopy(claim)
        metric={k:deepcopy(v['const']) for k,v in A.SCHEMA['$defs']['metric']['properties'].items() if 'const' in v}
        metric.update(construct='Application of covered objective',objective_id=priorities[0]['objective_id'],inclusion_rules=['Only rubric criteria explicitly tagged with this objective and application construct'],exclusion_rules=['Exclude recall and criteria for other objectives'],threshold=0.75,comparison_operator='>=')
        return dict(decision='maintain',rationale=deepcopy(claim),strategy_elements=[dict(previous_pointer='/draft/method',action='preserve',rationale=deepcopy(claim))],uncertainties=[deepcopy(claim)],evidence_requirements=[deepcopy(claim)],priorities=priorities,intervention=None,experiment=dict(status='prospective-pending-A06',hypothesis=deepcopy(claim),metric=metric))

    def run_plan(self,callback=None):
        t=self.t
        return A.complete(t.root,lambda:t.f.a02.registry,'synthetic-operator',self.source,t.sources['plan'],t.verification,self.authority,callback or self.generate)

    def test_publication_recovery(self):
        before={p:p.read_bytes() for p in self.t.root.rglob('*.json')}
        h=self.run_plan();self.assertEqual(h,self.run_plan());self.assertEqual(1,self.calls)
        r=json.loads(publication.read_published(self.t.root,h['plan']['artifact_path']));A.validate(r)
        self.assertIsNone(r['previous_experiment']['success'])
        self.assertEqual(self.t.sources['plan']['plan'],r['previous'])
        for p,b in before.items():self.assertEqual(b,p.read_bytes())

    def test_decisions(self):
        for decision in ('maintain','adjust','replace','defer'):
            def generate(*args):
                d=self.generate(*args);d['decision']=decision
                if decision in ('adjust','replace'):d['strategy_elements'][0]['action']='change'
                return d
            self.authority['authorization_id']=decision
            h=self.run_plan(generate)
            r=json.loads(publication.read_published(self.t.root,h['plan']['artifact_path']))
            self.assertEqual(decision,r['adaptation']['decision'])

    def test_operations(self):
        ops=self.t.f.a02.registry['grants'][0]['operations']
        for op in ('context.read','learner.process','artifact.persist','knowledge.reuse'):
            saved=list(ops);ops.remove(op)
            with self.subTest(op=op),self.assertRaises(Rejected):self.run_plan()
            ops[:]=saved

    def test_revocation_recovery(self):
        self.run_plan();self.t.f.a02.registry['grants'][0]['state']='revoked'
        with self.assertRaises(Rejected):self.run_plan()
        self.assertEqual(1,self.calls)

    def test_predecessor_and_integrity(self):
        self.t.sources['plan']['plan']['artifact_sha256']='0'*64
        with self.assertRaises(Rejected):self.run_plan()
        self.assertEqual(0,self.calls)

    def test_ownership(self):
        self.authority['binding']={**self.authority['binding'],'learner_id':'other'}
        with self.assertRaises(Rejected):self.run_plan()
        self.assertEqual(0,self.calls)

    def test_bad_semantic_outputs_no_retry(self):
        mutations=[lambda d:d['experiment']['metric'].pop('construct'),lambda d:d['experiment']['metric'].update(threshold=2),lambda d:d['experiment']['metric'].update(membership='frozen'),lambda d:d['experiment']['metric'].update(observed_outcomes=[True]),lambda d:d['priorities'][0].update(objective_id='uncovered'),lambda d:d['strategy_elements'][0].update(previous_pointer='/missing'),lambda d:d.update(decision='replace')]
        for mutate in mutations:
            def bad(*args):
                d=self.generate(*args);mutate(d);return d
            with self.assertRaises((Rejected,ValidationError)):self.run_plan(bad)
        self.assertEqual(len(mutations),self.calls)

    def test_intervention_and_authority(self):
        def intervention(*args):
            d=self.generate(*args);d['intervention']=deepcopy(args[0]['previous']['draft']['session']);return d
        self.run_plan(intervention)
        self.authority['authorization_id']='no-intervention';self.authority['intervention_allowed']=False
        with self.assertRaises(Rejected):self.run_plan(intervention)
        self.authority['authorization_id']='no-maintain';self.authority['allowed_decisions']=['defer']
        with self.assertRaises(Rejected):self.run_plan()

    def test_lost_ack_and_corruption(self):
        original=publication.persist
        def fail(root,path,data):
            receipt=original(root,path,data)
            if path.startswith('artifacts/learning-plan/0.2.0/'):raise OSError('lost ack')
            return receipt
        with patch.object(publication,'persist',fail),self.assertRaises(OSError):self.run_plan()
        h=self.run_plan();self.assertEqual(1,self.calls)
        (self.t.root/h['plan']['artifact_path']).write_bytes(b'{}')
        with self.assertRaises(ValidationError):self.run_plan()
        self.assertEqual(1,self.calls)

    def test_provenance(self):
        self.t.verification['a02_authorization']['objectives']=['other']
        with self.assertRaises((Rejected,ValidationError)):self.run_plan()
        self.assertEqual(0,self.calls)

    def test_no_keys(self):
        original=publication.read_published
        def read(root,path):
            self.assertNotIn(Path(path).name,('keyset.json','answer-key.json'))
            return original(root,path)
        with patch.object(publication,'read_published',read):self.run_plan()

    def test_explicit_metric_fields(self):
        # Independent schema validation isolates every required metric dimension.
        from jsonschema import Draft202012Validator
        schema={'$ref':'#/$defs/metric','$defs':A.SCHEMA['$defs']}
        metric={k:deepcopy(v['const']) for k,v in A.SCHEMA['$defs']['metric']['properties'].items() if 'const' in v}
        metric.update(construct='application',objective_id='covered',inclusion_rules=['application only'],exclusion_rules=['recall'],threshold=0.75,comparison_operator='>=')
        validator=Draft202012Validator(schema);validator.validate(metric)
        for field in metric:
            broken=deepcopy(metric);del broken[field]
            with self.subTest(field=field),self.assertRaises(ValidationError):validator.validate(broken)

    def test_defer_cannot_force_session(self):
        def invalid(*args):
            d=self.generate(*args);d['decision']='defer';d['intervention']=deepcopy(args[0]['previous']['draft']['session']);return d
        with self.assertRaises(Rejected):self.run_plan(invalid)

    def test_context_change_after_planning(self):
        def invalid(*args):
            d=self.generate(*args)
            (self.t.root/self.t.f.a02.auth['units'][0]['artifact_path']).write_bytes(b'{}')
            return d
        with self.assertRaises((Rejected,ValidationError)):self.run_plan(invalid)
        self.assertEqual(1,self.calls)
