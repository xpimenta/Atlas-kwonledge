"""Offline synthetic prospective integration using original A04/A02 chains."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import subprocess
import unittest
from unittest.mock import patch
from jsonschema import ValidationError
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'learning_plan'))
import test_adaptive
from contracts.assessment.diagnostic import Diagnostic
from contracts.assessment import prospective as P
from contracts.extraction.contract import Rejected, encode, sha
from contracts.curriculum import publication


class ProspectiveTests(unittest.TestCase):
    def setUp(self):
        self.a = test_adaptive.AdaptiveTests(); self.a.setUp(); self.addCleanup(self.a.doCleanups)
        self.a.authority['allowed_decisions'] = ['defer']
        def defer(*args):
            value = self.a.generate(*args); value['decision'] = 'defer'; return value
        self.h = self.a.run_plan(defer)
        self.f = self.a.t.f
        self.f.assignment['contract_version'] = '0.4.0'
        self.f.assignment['assignment_id'] = 'A106-prospective'
        self.f.scope['assignment_id'] = 'A106-prospective'
        self.f.scope['prospective'] = dict(authorization_id='separate-assessment-authorization', plan=self.h['plan'])
        self.f.assignment['prospective'] = deepcopy(self.f.scope['prospective'])
        self.inputs = dict(previous=self.a.t.sources['plan'], verification=self.a.t.verification)
        self.calls = 0
        self.d = self.fresh()
        def generate(*args):
            value = self.f.plan(*args); value['contract_version'] = '0.4.0'; return value
        self.assessment = self.d.freeze(generate)

    def fresh(self):
        return Diagnostic(self.f.a02.root, lambda: self.f.a02.registry, 'synthetic-operator',
                          self.f.assignment, lambda: self.f.inputs, 'simulated-approval', self.f.scope, self.inputs)

    def select(self, keys, rules):
        self.calls += 1
        self.assertEqual({'objective_id','construct','inclusion_rules','exclusion_rules'}, set(rules))
        return [dict(item_id=i['item_id'],criterion_id=c['criterion_id'],
                     included=i['dimension']=='application',unambiguous=True,construct_matches=True,
                     rationale='Synthetic A06 inclusion/exclusion judgment')
                for i in keys['items'] for c in keys['keys'][i['item_id']]['criteria']]

    def responses(self, answers=None):
        return {**self.d.base, 'assessment_sha256':sha(encode(self.assessment)), 'answers': answers or {}}

    def unexpected(self, *_):
        self.fail('Semantic retry')

    def test_freeze_submission_blind_grading_and_recovery(self):
        with self.assertRaises(FileNotFoundError): self.d.submit(self.responses())
        r=self.d.freeze_membership(self.select);P.validate(r,'receipt')
        self.assertEqual(2,r['denominator'])
        self.assertEqual(r,self.fresh().freeze_membership(self.unexpected))
        self.assertEqual(1,self.calls)
        submitted=self.d.submit(self.responses())
        packet=self.d.grading_input(submitted['artifact_sha256'])
        self.assertEqual({'keyset','responses','keyset_sha256','responses_sha256'},set(packet))
        self.assertNotIn('prospective',packet['keyset'])
        def judge(keys,responses):
            self.assertEqual(packet['keyset'],keys)
            return dict(contract_version='0.4.0',keyset_sha256=sha(encode(keys)),responses_sha256=sha(encode(responses)),unambiguous=True,items={})
        self.d.complete(judge,submitted['artifact_sha256'])
        self.assertEqual(0,self.d.read('result','result')['earned'])
        self.assertEqual(r,P.verify(self.fresh()))
        record=json.loads(publication.read_published(self.d.root,r['membership']['artifact_path']))
        self.assertEqual('count-as-not-met-in-fixed-denominator',record['metric']['missing_response'])
        self.assertEqual(2,record['denominator'])
        # A genuinely fresh interpreter verifies the receipt without semantic code.
        arguments=[]
        values={'registry':self.f.a02.registry,'assignment':self.f.assignment,
                'scope-authorization':self.f.scope,'upstream':self.f.inputs,
                'prospective-verification':self.inputs}
        for name,value in values.items():
            target=self.d.root/(name+'.json');target.write_bytes(encode(value))
            arguments.extend(['--'+name,str(target)])
        process=subprocess.run([sys.executable,'-B','-m','contracts.assessment.diagnostic',
            'verify-membership','--workspace-root',str(self.d.root),'--principal','synthetic-operator',
            '--evidence-status','simulated-approval',*arguments],capture_output=True,timeout=60)
        self.assertEqual(0,process.returncode,process.stderr.decode())
        self.assertEqual(r,json.loads(process.stdout))

    def test_rejects_bad_selection_without_retry(self):
        mutations=[lambda r:r.append(deepcopy(r[0])),lambda r:r.pop(),
                   lambda r:r[0].update(unambiguous=False),lambda r:r[0].update(construct_matches=False),
                   lambda r:[v.update(included=False) for v in r],lambda r:r[0].update(criterion_id='absent')]
        for mutate in mutations:
            def bad(*args):
                r=self.select(*args);mutate(r);return r
            with self.assertRaises((Rejected,ValidationError)): self.d.freeze_membership(bad)
        self.assertEqual(len(mutations),self.calls)

    def test_retrospective_even_empty_response(self):
        self.d.save('responses',self.responses(),'responses')
        with self.assertRaisesRegex(Rejected,'E_RETROSPECTIVE'):self.d.freeze_membership(self.select)
        self.assertEqual(0,self.calls)

    def test_lost_ack_and_changed_rubric(self):
        original=publication.persist
        def fail(root,path,data):
            receipt=original(root,path,data)
            if path.endswith('prospective-membership.json'):raise OSError('lost ack')
            return receipt
        with patch.object(publication,'persist',fail),self.assertRaises(OSError):self.d.freeze_membership(self.select)
        self.fresh().freeze_membership(self.unexpected)
        self.assertEqual(1,self.calls)
        key=self.d.read('answer-key','keyset');key['keys']['q1']['criteria'][0]['requirement']='changed'
        (self.d.root/self.d.path('answer-key')).write_bytes(encode(key))
        with self.assertRaises((Rejected,ValidationError)):self.d.submit(self.responses())

    def test_authorization_and_plan_integrity(self):
        self.d.freeze_membership(self.select)
        self.f.a02.registry['grants'][0]['state']='revoked'
        with self.assertRaises(Rejected):P.verify(self.d)
        self.f.a02.registry['grants'][0]['state']='active'
        (self.d.root/self.h['plan']['artifact_path']).write_bytes(b'{}')
        with self.assertRaises(Rejected):self.d.submit(self.responses())

    def test_separate_scope_required(self):
        self.f.scope.pop('prospective')
        with self.assertRaises(ValidationError):self.fresh()

    def test_receipt_schema_binding_and_immutable_denominator(self):
        r=self.d.freeze_membership(self.select)
        record=P.read(self.d);base,keys=P.context(self.d)
        mutations=[lambda v:v.update(construct='different'),
                   lambda v:v.update(objective_id='different'),
                   lambda v:v.update(denominator=1),
                   lambda v:v['members'].append(deepcopy(v['members'][0])),
                   lambda v:v['metric'].update(threshold=0.1),
                   lambda v:v['binding'].update(learner_id='other'),
                   lambda v:v['assessment'].update(artifact_sha256='0'*64)]
        for mutate in mutations:
            value=deepcopy(record);mutate(value)
            with self.assertRaises((Rejected,ValidationError)):P.check(value,base,keys)
        for field in record:
            value=deepcopy(record);value.pop(field)
            with self.assertRaises(ValidationError):P.validate(value)
        self.assertNotIn('metric',r)
        self.assertNotIn('decisions',r)
        self.assertEqual({'existing_receipt':r},P.selection_input(self.d))

    def test_objective_and_context_change_during_selection(self):
        def changed_objective(keys,rules):
            value=self.select(keys,rules)
            for i in keys['items']:i['objective_id']='other'
            # Exact objective validation independent of the semantic attestation.
            base,_=P.context(self.d)
            members=[dict(item_id=r['item_id'],criterion_id=r['criterion_id']) for r in value if r['included']]
            with self.assertRaisesRegex(Rejected,'E_MEMBERSHIP_OBJECTIVE'):
                P.check({**base,'decisions':value,'members':members,'denominator':len(members)},base,keys)
            (self.d.root/self.h['plan']['artifact_path']).write_bytes(b'{}')
            return value
        with self.assertRaises(Rejected):self.d.freeze_membership(changed_objective)
        with self.assertRaises(FileNotFoundError):P.read(self.d)
        self.assertEqual(1,self.calls)
