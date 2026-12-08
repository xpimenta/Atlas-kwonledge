"""Offline synthetic interactions only; no native execution or Lab data."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'learning_plan'))
import test_plan
from contracts.tutoring import session
from contracts.curriculum import publication
from contracts.extraction.contract import Rejected
from jsonschema import ValidationError, Draft202012Validator

class SessionTests(unittest.TestCase):
    def setUp(self):
        self.p=test_plan.PlanTests(); self.p.setUp(); self.addCleanup(self.p.doCleanups)
        self.source=self.p.run_plan(); self.f=self.p.f
        self.execution=dict(authorization_id='synthetic-execution',session_id='synthetic-session',binding=deepcopy(self.source['binding']),execute=True,minutes=15,plan=deepcopy(self.source['plan']))
        self.s=self.make()
    def make(self):
        return session.Session(self.f.a02.root,lambda:self.f.a02.registry,'synthetic-operator',self.source,self.f.scope['curriculum'],self.f.a02.auth,self.f.inputs,self.execution)
    def turn(self, kind, seconds=1):
        return dict(activity=0,kind=kind,text='Synthetic '+kind,knowledge=deepcopy(self.source['teaching_context']['session']['activities'][0]['knowledge']),observations=[],elapsed_seconds=seconds,time_source='synthetic operator measurement')
    def test_progress_report_recovery(self):
        ref=self.s.start()
        for i,k in enumerate(['explanation','worked_example','participation_request','learner_response','feedback','adaptation','activity_completed','completion']):
            ref=self.s.advance(ref,self.turn(k,i+1))
        self.assertEqual('completed',self.make().recover(ref)['status'])
        result=self.s.report(ref,['Synthetic remaining uncertainty'],['Guided practice only; independent follow-up pending'])
        self.assertEqual(result,self.s.report(ref,['Synthetic remaining uncertainty'],['Guided practice only; independent follow-up pending']))
        data=json.loads(publication.read_published(self.f.a02.root,result['report']['artifact_path']))
        schema=json.loads(Path('contracts/tutoring/report-0.1.0.schema.json').read_text())
        Draft202012Validator.check_schema(schema); Draft202012Validator(schema).validate(data)
        self.assertEqual([],data['incomplete_activities'])
        self.assertEqual('Synthetic learner_response',data['record']['turns'][3]['text'])
        with self.assertRaises(Rejected): self.s.report(ref,['Changed'],[])
        with self.assertRaises(Rejected): self.s.advance(ref,self.turn('explanation',9))
    def test_interruption_unknown_time(self):
        ref=self.s.advance(self.s.start(),self.turn('interruption',None))
        result=self.s.report(ref,['Activity interrupted'],[])
        data=json.loads(publication.read_published(self.f.a02.root,result['report']['artifact_path']))
        self.assertEqual([0],data['incomplete_activities'])
        self.assertIsNone(data['record']['turns'][0]['elapsed_seconds'])
    def test_recovery_verifies_upstream_twice_independent_of_history_length(self):
        ref=self.s.advance(self.s.start(),self.turn('interruption',None))
        from unittest.mock import patch
        with patch.object(self.s,'verify',wraps=self.s.verify) as verify:
            self.s.recover(ref)
        self.assertEqual(2,verify.call_count)
    def test_explicit_authorization(self):
        self.execution['execute']=False
        with self.assertRaises(ValidationError): self.make()
    def test_budget(self):
        self.execution['minutes']=14
        with self.assertRaises(Rejected): self.make()
    def test_owner(self):
        self.execution['binding']['learner_id']='other'
        with self.assertRaises(Rejected): self.make()
    def test_descriptor_context(self):
        self.source['teaching_context']['session']['activities'][0]['instruction']='Substitution'
        with self.assertRaises(Rejected): self.make()
    def test_descriptor_digest(self):
        self.source['plan']['artifact_sha256']='0'*64
        with self.assertRaises(Rejected): self.make()
    def test_scope_and_progression(self):
        ref=self.s.start()
        for kind in ['feedback','learner_response','activity_completed','completion']:
            with self.subTest(kind=kind),self.assertRaises(Rejected): self.s.advance(ref,self.turn(kind))
        turn=self.turn('explanation');turn['knowledge'][0]['artifact_sha256']='0'*64
        with self.assertRaises(Rejected): self.s.advance(ref,turn)
        turn=self.turn('explanation');turn['activity']=99
        with self.assertRaises(Rejected): self.s.advance(ref,turn)
    def test_time_bounds(self):
        ref=self.s.start()
        for seconds in [None,900,901]:
            with self.subTest(seconds=seconds),self.assertRaises(Rejected): self.s.advance(ref,self.turn('explanation',seconds))
        ref=self.s.advance(ref,self.turn('explanation',2))
        with self.assertRaises(Rejected): self.s.advance(ref,self.turn('explanation',1))
        self.s.advance(ref,self.turn('interruption',901))
    def test_evidence_and_schema(self):
        turn=self.turn('explanation');turn['observations']=[dict(status='observed',text='unsupported',basis_turns=[0])]
        with self.assertRaises(Rejected): self.s.advance(self.s.start(),turn)
        turn=self.turn('explanation');turn['answer_key']='forbidden'
        with self.assertRaises(ValidationError): session.validate(turn,'turn')
    def test_revocation_recovery(self):
        ref=self.s.start();self.f.a02.registry['grants'][0]['state']='revoked'
        with self.assertRaises(Rejected): self.s.recover(ref)
    def test_current_goal_owner(self):
        ref=self.s.start();self.f.a02.registry['goals'][0]['learner_id']='other'
        with self.assertRaises(Rejected): self.s.recover(ref)
    def test_immutable_retry_and_conflict(self):
        ref=self.s.start(); turn=self.turn('explanation')
        first=self.s.advance(ref,turn)
        self.assertEqual(first,self.s.advance(ref,turn))
        turn['text']='Different native interaction'
        with self.assertRaises(Rejected): self.s.advance(ref,turn)
    def test_corruption(self):
        ref=self.s.start();(self.f.a02.root/ref['artifact_path']).write_bytes(b'{}')
        with self.assertRaises(Rejected): self.s.recover(ref)
    def test_active_report(self):
        with self.assertRaises(Rejected): self.s.report(self.s.start(),[],[])
    def test_upstream_reverified(self):
        ref=self.s.start(); unit=self.f.a02.auth['units'][0]
        (self.f.a02.root/unit['artifact_path']).write_bytes(b'{}')
        with self.assertRaises((Rejected,ValidationError)): self.s.recover(ref)
    def test_interrupted_acknowledgement(self):
        from unittest.mock import patch
        ref=self.s.start(); turn=self.turn('explanation'); original=publication.persist
        def interrupted(root,path,data):
            original(root,path,data)
            if path==self.s.path(1): raise OSError('synthetic acknowledgement lost')
            return original(root,path,data)
        with patch.object(publication,'persist',interrupted),self.assertRaises(OSError): self.s.advance(ref,turn)
        recovered=self.s.advance(ref,turn)
        self.assertEqual(1,len(self.s.recover(recovered)['turns']))
    def test_operation_revocation(self):
        ref=self.s.start(); ops=self.f.a02.registry['grants'][0]['operations']
        for op in ['context.read','learner.process','artifact.persist','knowledge.reuse']:
            saved=list(ops);ops.remove(op)
            with self.subTest(op=op),self.assertRaises(Rejected): self.s.advance(ref,self.turn('explanation'))
            ops[:]=saved

    def test_execution_bound_to_plan(self):
        self.execution['plan']['artifact_sha256']='0'*64
        with self.assertRaises(Rejected): self.make()
