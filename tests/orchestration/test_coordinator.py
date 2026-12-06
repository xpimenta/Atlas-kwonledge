"""Offline synthetic operational controls; no native execution."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'learner_profile'))
import test_profile
from contracts.orchestration import coordinator as C
from contracts.extraction.contract import Rejected
from jsonschema import ValidationError

class CoordinationTests(unittest.TestCase):
    def setUp(self):
        self.f=test_profile.ProfileTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.root=self.f.f.a02.root;self.registry=lambda:self.f.f.a02.registry
        self.s=C.start(self.root,self.registry,'synthetic-operator','coord-103',self.f.h)

    def apply(self,kind,actor='operator',payload=None,**kw):
        e=dict(id=self.s['stage']+':'+kind,kind=kind,actor=actor,reason='synthetic operator evidence',payload=payload)
        self.s=C.change(self.root,self.registry,'synthetic-operator',self.s,e,**kw)
        return e

    def authorize(self):
        a=dict(assignment_id=self.s['assignment_id'],binding=self.s['binding'],agent_id=self.s['agent_id'],input_sha256=C.sha(C.encode(self.s['input'])),dispatch=True,expenditure=False,strategic_change=False)
        self.apply('authorize',authority=a)

    def ready(self):
        return C.eligible(self.root,self.registry,'synthetic-operator',self.s)

    def test_authorization_and_dependencies(self):
        with self.assertRaises(Rejected):self.ready()
        with self.assertRaises(Rejected):self.apply('authorize')
        self.authorize(); self.assertEqual('A03',self.ready()['agent_id'])
        with self.assertRaises(Rejected):self.apply('complete','A03',self.f.h)
        self.s['dependencies']=['missing coverage']
        with self.assertRaises(Rejected):self.ready()

    def test_duplicate_uncertain_interruption_recovery(self):
        self.authorize();e=self.apply('prepare','A00')
        self.assertEqual(self.s,C.change(self.root,self.registry,'synthetic-operator',self.s,e))
        with self.assertRaises(Rejected):self.ready()
        self.apply('interrupt');self.apply('resume')
        self.s,r=C.checkpoint(self.root,self.registry,'synthetic-operator',self.s)
        self.assertEqual(self.s,C.restore(self.root,self.registry,'synthetic-operator',r))
        with self.assertRaises(Rejected):self.ready()
        self.apply('delivered')
        self.assertEqual('pending',self.s['completion'])
        self.s,r2=C.checkpoint(self.root,self.registry,'synthetic-operator',self.s,r)
        self.assertEqual(r,self.s['previous_checkpoint'])
        self.f.f.a02.registry['grants'][0]['state']='revoked'
        with self.assertRaises(Rejected):C.restore(self.root,self.registry,'synthetic-operator',r2)

    def test_completion_and_role_boundary(self):
        self.authorize();self.apply('prepare','A00')
        with self.assertRaises(Rejected):self.apply('complete','A04',self.f.run_profile())
        self.apply('complete','A03',self.f.run_profile())
        self.assertEqual('A04',self.s['agent_id'])
        self.assertEqual(['dispatch'],self.s['pending_authorizations'])
        self.assertEqual(1,self.f.calls)

    def test_missing_publication_never_semantic_retry(self):
        self.authorize();self.apply('prepare','A00')
        with self.assertRaises(Rejected):self.apply('complete','A03',self.f.h)
        self.assertEqual(0,self.f.calls)

    def test_fail_closed(self):
        for mutate in (lambda s:s.update(contract_version='9.0.0'),lambda s:s.update(agent_id='A06'),lambda s:s.update(responsibility='grade')):
            bad=deepcopy(self.s);mutate(bad)
            with self.assertRaises((Rejected,ValidationError)):C.validate(bad)
        with self.assertRaises(Rejected):self.apply('retry')
        self.authorize();self.s['hops']=2
        with self.assertRaises(Rejected):self.ready()
        self.s['hops']=0;self.s['blockers']=['insufficient knowledge coverage']
        with self.assertRaises(Rejected):self.ready()

    def test_duplicate_conflict_and_integrity(self):
        self.authorize()
        with self.assertRaises(Rejected):self.apply('authorize',payload={'different':True})
        self.s,r=C.checkpoint(self.root,self.registry,'synthetic-operator',self.s)
        r['artifact_sha256']='0'*64
        with self.assertRaises(Rejected):C.restore(self.root,self.registry,'synthetic-operator',r)

    def test_full_bounded_chain(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'learning_plan'))
        import test_plan
        t=test_plan.PlanTests();t.setUp();self.addCleanup(t.doCleanups)
        self.root=t.f.a02.root;self.registry=lambda:t.f.a02.registry
        self.s=C.start(self.root,self.registry,'synthetic-operator','chain',t.p.h)
        self.authorize();self.apply('prepare','A00');self.apply('complete','A03',t.source)
        self.authorize();self.apply('prepare','A00')
        h=t.run_plan()
        verification=dict(curriculum_reference=t.f.scope['curriculum'],curriculum_authorization=t.f.a02.auth,inputs=t.f.inputs,budget=t.budget)
        self.apply('complete','A04',h,verification=verification)
        self.assertEqual('verified',self.s['completion']);self.assertEqual(2,self.s['hops'])
        with self.assertRaises(Rejected):self.ready()
        self.assertEqual(1,t.calls)

    def test_adaptive_defer_recovery_blocks_downstream(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'learning_plan'))
        import test_adaptive
        t=test_adaptive.AdaptiveTests();t.setUp();self.addCleanup(t.doCleanups)
        def defer(*args):
            draft=t.generate(*args);draft['decision']='defer';return draft
        h=t.run_plan(defer)
        result=C.observe_adaptive(t.t.root,lambda:t.t.f.a02.registry,'synthetic-operator',t.source,t.t.sources['plan'],t.t.verification,t.authority,'adaptive-observation')
        self.assertEqual(h,result['handoff']);self.assertIsNone(result['next_action'])
        self.assertEqual('deferred',result['state']['stage'])
        _,receipt=C.checkpoint(t.t.root,lambda:t.t.f.a02.registry,'synthetic-operator',result['state'])
        self.assertEqual('deferred',C.restore(t.t.root,lambda:t.t.f.a02.registry,'synthetic-operator',receipt)['stage'])
        self.assertEqual('blocked',result['downstream_execution']);self.assertEqual(1,t.calls)

    def test_checkpoint_history_cannot_be_truncated(self):
        self.authorize()
        self.s,r=C.checkpoint(self.root,self.registry,'synthetic-operator',self.s)
        self.s['history']=[]
        with self.assertRaises(Rejected):C.checkpoint(self.root,self.registry,'synthetic-operator',self.s,r)

    def test_dispatch_does_not_authorize_expense(self):
        self.s['pending_authorizations'].append('expenditure')
        with self.assertRaises(Rejected):self.authorize()
