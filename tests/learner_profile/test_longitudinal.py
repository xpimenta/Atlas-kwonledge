"""Synthetic offline longitudinal controls; callbacks are fixtures, not learning evidence."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
from jsonschema import ValidationError, Draft202012Validator
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tutoring'))
import test_session
from contracts.learner_profile import longitudinal as L
from contracts.curriculum import publication
from contracts.extraction.contract import Rejected, encode, sha


class LongitudinalTests(unittest.TestCase):
    def setUp(self):
        self.t=test_session.SessionTests()
        original=test_session.test_plan.PlanTests.generate
        def four_activities(instance,*args):
            draft=original(instance,*args)
            activity=draft['session']['activities'][0]
            draft['session']['activities']=[{**deepcopy(activity),'minutes':m} for m in (3,4,4,4)]
            return draft
        with patch.object(test_session.test_plan.PlanTests,'generate',four_activities):self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        t=self.t;self.f=t.f;self.root=self.f.a02.root
        initial=deepcopy(t.p.p.h);self.scopes={'initial':deepcopy(self.f.scope)}
        ref=t.s.start();seconds=0
        for index in (0,1):
            for kind in ('participation_request','learner_response','activity_completed'):
                seconds+=1;turn=t.turn(kind,seconds);turn['activity']=index
                ref=t.s.advance(ref,turn)
        turn=t.turn('interruption',None);turn['activity']=2
        ref=t.s.advance(ref,turn)
        terminal=t.s.report(ref,['Incomplete synthetic intervention'],['Effectiveness unknown'])
        self.f.assignment['assignment_id']='A097-post';self.f.scope['assignment_id']='A097-post'
        d=self.f.fresh();assessment=d.freeze(self.f.plan)
        from test_diagnostic import example
        receipt=d.submit({**d.base,'assessment_sha256':sha(encode(assessment)),'answers':example.ANSWERS})
        def predetermined_full_score(*args):
            judgment=self.f.judge(*args)
            for row in judgment['items'].values():
                for criterion in row.values():criterion['met']=True
            return judgment
        subsequent=d.complete(predetermined_full_score,receipt['artifact_sha256'])
        self.scopes['subsequent']=deepcopy(self.f.scope)
        self.sources=dict(previous=t.p.source,initial=initial,subsequent=subsequent,plan=t.source,session=terminal)
        self.chronology=dict(contract_version='0.1.0',binding=initial['binding'],authorization_id='synthetic-chronology',source='caller-attested',events=[dict(stage=k,descriptor_sha256=sha(encode(self.sources[k])),at=f'2026-12-01T00:00:0{i}Z') for i,k in enumerate(['initial','previous','plan','session','subsequent'])])
        self.procedural=dict(contract_version='0.1.0',binding=initial['binding'],authorization_id='synthetic-procedural',source='reported-runtime',verification='not-independently-verified',limitations=['Synthetic report of prior response exposure after freezing; isolated grading reported.'])
        self.sources.update(chronology=self.store('chronology',self.chronology),procedural_evidence=self.store('procedural',self.procedural))
        self.verification=dict(curriculum=self.f.scope['curriculum'],a02_authorization=self.f.a02.auth,inputs=self.f.inputs,execution=t.execution,assessment_scopes=self.scopes)
        self.calls=0

    def store(self,name,value):
        data=encode(value);path=f'artifacts/synthetic-{name}-{sha(data)}.json'
        publication.persist(self.root,path,data)
        return dict(artifact_path=path,artifact_sha256=sha(data))

    def analyze(self,context,comparison,experiment):
        self.calls+=1
        claim=dict(text='Synthetic observation with uncertainty',support=[dict(artifact='subsequent_result',pointer='/items/0')])
        result={k:[deepcopy(claim)] for k in L.SCHEMA['$defs']['analysis']['properties'] if k not in ('comparability','hypothesis_updates')}
        result['procedural_and_assessment_quality_limitations']=[dict(text='Reported, unverified procedural limitation',support=[dict(artifact='procedural_evidence',pointer='/limitations/0')])]
        result['comparability']=dict(status='not_established',rationale=deepcopy(claim))
        result['hypothesis_updates']=[dict(prior_pointer=f'/analysis/provisional_hypotheses/{i}',disposition='inconclusive',rationale=dict(text='Incomplete exposure and limited comparison',support=[dict(artifact='previous',pointer=f'/analysis/provisional_hypotheses/{i}'),dict(artifact='session',pointer='/incomplete_activities')])) for i in range(len(context['previous']['analysis']['provisional_hypotheses']))]
        return result

    def run_analysis(self,callback=None):
        return L.complete(self.root,lambda:self.f.a02.registry,'synthetic-operator',self.sources,self.verification,callback or self.analyze)

    def test_preservation_recovery_and_schema(self):
        before={p:p.read_bytes() for p in self.root.rglob('*.json')}
        h=self.run_analysis();record=json.loads(publication.read_published(self.root,h['profile']['artifact_path']))
        Draft202012Validator(L.SCHEMA).validate(record)
        self.assertEqual(self.sources['previous'],h['previous'])
        self.assertEqual(3,record['comparison']['earned_difference'])
        self.assertEqual(50,record['comparison']['percentage_point_difference'])
        self.assertEqual(6,record['comparison']['subsequent_earned'])
        self.assertEqual(3,record['comparison']['initial_earned'])
        self.assertEqual('unevaluable',record['experiment']['status']);self.assertIsNone(record['experiment']['success'])
        self.assertEqual('inconclusive',record['analysis']['hypothesis_updates'][0]['disposition'])
        self.assertEqual(h,self.run_analysis());self.assertEqual(1,self.calls)
        for path,data in before.items():self.assertEqual(data,path.read_bytes())

    def test_authorization_and_recovery(self):
        self.run_analysis();self.f.a02.registry['grants'][0]['state']='revoked'
        with self.assertRaises(Rejected):self.run_analysis()
        self.assertEqual(1,self.calls)

    def test_operations(self):
        ops=self.f.a02.registry['grants'][0]['operations']
        for op in ('context.read','learner.process','artifact.persist','knowledge.reuse'):
            saved=list(ops);ops.remove(op)
            with self.subTest(op=op),self.assertRaises(Rejected):self.run_analysis()
            ops[:]=saved

    def test_integrity(self):
        self.sources['subsequent']['result']['artifact_sha256']='0'*64
        with self.assertRaises(Rejected):self.run_analysis()
        self.assertEqual(0,self.calls)

    def test_chronology(self):
        for mode in ('order','reference','missing','date'):
            c=deepcopy(self.chronology)
            if mode=='order':c['events'][4]['at']=c['events'][0]['at']
            if mode=='reference':c['events'][4]['descriptor_sha256']='0'*64
            if mode=='missing':c['events'].pop()
            if mode=='date':c['events'][4]['at']='not-a-date'
            self.sources['chronology']=self.store(mode,c)
            with self.subTest(mode=mode),self.assertRaises((Rejected,ValidationError)):self.run_analysis()
        self.assertEqual(0,self.calls)

    def test_bindings_and_scope(self):
        self.verification['assessment_scopes']['subsequent']['competency']['name']='Different'
        with self.assertRaises((Rejected,ValidationError)):self.run_analysis()

    def test_procedural_evidence_is_separate(self):
        p=deepcopy(self.procedural);p['binding']={**p['binding'],'learner_id':'other'}
        self.sources['procedural_evidence']=self.store('wrong-owner',p)
        with self.assertRaises(Rejected):self.run_analysis()

    def test_invalid_hypothesis_and_support_no_retry(self):
        def invalid(*args):
            a=self.analyze(*args);a['hypothesis_updates'][0]['prior_pointer']='/analysis/provisional_hypotheses/99';return a
        with self.assertRaises(Rejected):self.run_analysis(invalid)
        self.assertEqual(1,self.calls)

    def test_no_semantic_retry_on_error(self):
        def failure(*args):self.calls+=1;raise RuntimeError('synthetic native failure')
        with self.assertRaises(RuntimeError):self.run_analysis(failure)
        self.assertEqual(1,self.calls)

    def test_recover_lost_publication_ack(self):
        original=publication.persist
        def fail(root,path,data):
            receipt=original(root,path,data)
            if path.startswith('artifacts/learner-profile/0.2.0/'):raise OSError('lost acknowledgement')
            return receipt
        with patch.object(publication,'persist',fail),self.assertRaises(OSError):self.run_analysis()
        self.run_analysis();self.assertEqual(1,self.calls)

    def test_corrupted_output_does_not_repeat_analysis(self):
        h=self.run_analysis();(self.root/h['profile']['artifact_path']).write_bytes(b'{}')
        with self.assertRaises(ValidationError):self.run_analysis()
        self.assertEqual(1,self.calls)

    def test_hypothesis_dispositions(self):
        def update(*args):
            a=self.analyze(*args);a['hypothesis_updates'][0]['disposition']='challenged';return a
        h=self.run_analysis(update)
        record=json.loads(publication.read_published(self.root,h['profile']['artifact_path']))
        self.assertEqual('challenged',record['analysis']['hypothesis_updates'][0]['disposition'])

    def test_incomplete_exposure_preserved(self):
        def inspect(context,*args):
            self.assertEqual([0,1],context['session']['completed_activities'])
            self.assertEqual([2,3],context['session']['incomplete_activities'])
            self.assertEqual('interrupted',context['session']['record']['status'])
            return self.analyze(context,*args)
        self.run_analysis(inspect)

    def test_status_and_plan_bindings(self):
        self.sources['session']['status']='completed'
        with self.assertRaises(Rejected):self.run_analysis()
        self.assertEqual(0,self.calls)

    def test_missing_hypothesis_update(self):
        def invalid(*args):
            a=self.analyze(*args);a['hypothesis_updates']=[];return a
        with self.assertRaises(ValidationError):self.run_analysis(invalid)

    def test_semantic_cannot_change_numerical_contract(self):
        def invalid(context,comparison,experiment):
            comparison['earned_difference']=99;experiment['success']=True
            return self.analyze(context,comparison,experiment)
        h=self.run_analysis(invalid)
        record=json.loads(publication.read_published(self.root,h['profile']['artifact_path']))
        self.assertEqual(3,record['comparison']['earned_difference'])
        self.assertIsNone(record['experiment']['success'])

    def test_no_answer_key_read(self):
        original=publication.read_published
        def no_keys(root,path):
            self.assertNotIn(Path(path).name,('keyset.json','answer-key.json'))
            return original(root,path)
        with patch.object(publication,'read_published',no_keys):self.run_analysis()

    def test_upstream_change_during_analysis(self):
        def corrupt(*args):
            a=self.analyze(*args)
            (self.root/self.f.a02.auth['units'][0]['artifact_path']).write_bytes(b'{}')
            return a
        with self.assertRaises((Rejected,ValidationError)):self.run_analysis(corrupt)
