"""Synthetic offline A04; no model, Lab artifacts or runtime evidence."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'learner_profile'))
import test_profile as profile_fixture
from contracts.learning_plan import plan
from contracts.curriculum import publication
from contracts.extraction.contract import Rejected, encode, sha
from jsonschema import ValidationError


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.p = profile_fixture.ProfileTests()
        self.p.setUp()
        self.addCleanup(self.p.doCleanups)
        self.source = self.p.run_profile()
        self.f = self.p.f
        self.budget = {'authorization_id':'synthetic-budget-089','binding':deepcopy(self.source['binding']), 'minutes':20}
        self.calls = 0

    def generate(self, learner, curriculum, budget):
        self.calls += 1
        oid = next(k for k,v in curriculum['assessments'].items() if v['contribution'] is not None)
        support = [{'artifact':'profile','pointer':'/analysis/observed_performance/0'},
                   {'artifact':'curriculum','pointer':'/assessments/'+oid}]
        decision = {'text':'Synthetic provisional decision from partial evidence', 'support':support}
        digests = curriculum['assessments'][oid]['supporting_units']
        refs = [{k:u['reference'][k] for k in ('artifact_path','artifact_sha256')} for u in curriculum['units'] if u['reference']['artifact_sha256'] in digests]
        return {'objectives':[{'objective_id':oid,'priority':1,'rationale':deepcopy(decision),'knowledge':refs}],
                'method':{'status':'provisional','choice':deepcopy(decision)},
                'session':{'minutes':15,'activities':[{'objective_id':oid,'instruction':'Compare validated examples; explain distinctions using the cited material.', 'minutes':15,'knowledge':refs}]},
                'experiment':{'status':'provisional','hypothesis':deepcopy(decision),'expected_observations':['More accurate distinctions in guided practice'],
                              'supporting_observation':'A06 independently observes accurate distinctions on new tasks',
                              'challenging_observation':'The same confusion persists on independent tasks',
                              'success_criterion':{'metric':'Correct distinctions on independent follow-up tasks','threshold':2,'unit':'of 2 tasks'},'observed_outcomes':[]},
                'followup':{'owner':'A06','requirements':['Independently design new covered tasks after the session; record item-level evidence; no retention or causal inference from this comparison.'], 'independent':True,'questions_and_keys':'excluded'},
                'remaining_gaps':[deepcopy(decision)]}

    def run_plan(self, callback=None):
        return plan.complete(self.f.a02.root, lambda:self.f.a02.registry, 'synthetic-operator',self.source,
                             self.f.scope['curriculum'], self.f.a02.auth, self.f.inputs, self.budget, callback or self.generate)

    def reject_draft(self, mutate, error=(Rejected,ValidationError)):
        def generate(*args):
            draft=self.generate(*args); mutate(draft); return draft
        with self.assertRaises(error): self.run_plan(generate)

    def test_publication_recovery_handoff(self):
        result=self.run_plan()
        plan.validate(result,'handoff')
        data=publication.read_published(self.f.a02.root,result['plan']['artifact_path'])
        self.assertEqual(sha(data),result['plan']['artifact_sha256'])
        record=json.loads(data)
        self.assertEqual('partial',record['coverage'])
        self.assertEqual([],result['teaching_context']['experiment']['observed_outcomes'])
        self.assertEqual(result,self.run_plan())
        self.assertEqual(1,self.calls)
        with self.assertRaises(Rejected): publication.persist(self.f.a02.root,result['plan']['artifact_path'],b'{}')

    def test_missing_budget(self):
        self.budget={}
        with self.assertRaises(ValidationError): self.run_plan()
        self.assertEqual(0,self.calls)

    def test_invalid_budget_values(self):
        for value in (0,-1,True,1.5,1441):
            self.budget['minutes']=value
            with self.assertRaises(ValidationError): self.run_plan()

    def test_budget_owner(self):
        self.budget['binding']['learner_id']='other'
        with self.assertRaises(Rejected): self.run_plan()

    def test_over_budget(self):
        self.budget['minutes']=10
        with self.assertRaisesRegex(Rejected,'E_PLAN_TIME'): self.run_plan()

    def test_activity_total(self):
        self.reject_draft(lambda d:d['session'].update(minutes=14))

    def test_objective_outside_curriculum(self):
        self.reject_draft(lambda d:d['objectives'][0].update(objective_id='invented'))

    def test_uncovered_objective(self):
        self.reject_draft(lambda d:d['objectives'][0].update(objective_id='synthesis'))

    def test_wrong_knowledge(self):
        self.reject_draft(lambda d:d['objectives'][0]['knowledge'][0].update(artifact_sha256='0'*64))

    def test_evidence_pointer(self):
        self.reject_draft(lambda d:d['method']['choice']['support'][0].update(pointer='/analysis/missing'))

    def test_both_evidence_sources_required(self):
        self.reject_draft(lambda d:d['experiment']['hypothesis']['support'].pop())

    def test_objective_evidence_binding(self):
        self.reject_draft(lambda d:d['objectives'][0]['rationale']['support'][1].update(pointer='/assessments/recognition/gap'))

    def test_observed_outcome_forbidden(self):
        self.reject_draft(lambda d:d['experiment']['observed_outcomes'].append('Mastery achieved'))

    def test_keys_and_extra_fields_forbidden(self):
        self.reject_draft(lambda d:d['followup'].update(answer_key={'q1':'a'}))

    def test_not_established_method(self):
        self.reject_draft(lambda d:d['method'].update(status='effective'))

    def test_profile_digest(self):
        self.source['profile']['artifact_sha256']='0'*64
        with self.assertRaises(Rejected): self.run_plan()
        self.assertEqual(0,self.calls)

    def test_curriculum_digest(self):
        self.f.scope['curriculum']['artifact_sha256']='0'*64
        with self.assertRaises(Rejected): self.run_plan()

    def test_curriculum_competency(self):
        self.f.a02.auth['competency']['section']='Other'
        with self.assertRaises(Rejected): self.run_plan()

    def test_upstream_integrity(self):
        ref=self.f.a02.auth['units'][0]
        (self.f.a02.root/ref['artifact_path']).write_bytes(b'{}')
        with self.assertRaises((Rejected,ValidationError)): self.run_plan()
        self.assertEqual(0,self.calls)

    def test_revocation_and_public_reuse(self):
        for op in ('context.read','learner.process','artifact.persist','knowledge.reuse'):
            operations=self.f.a02.registry['grants'][0]['operations']
            saved=list(operations); operations.remove(op)
            with self.subTest(op=op),self.assertRaises(Rejected): self.run_plan()
            operations[:]=saved

    def test_revoked_after_semantics(self):
        def generate(*args):
            draft=self.generate(*args)
            self.f.a02.registry['grants'][0]['state']='revoked'
            return draft
        with self.assertRaises(Rejected): self.run_plan(generate)

    def test_recovery_requires_current_authorization(self):
        self.run_plan()
        self.f.a02.registry['grants'][0]['state']='revoked'
        with self.assertRaises(Rejected): self.run_plan()
        self.assertEqual(1,self.calls)

    def test_corruption_stops_recovery(self):
        result=self.run_plan()
        (self.f.a02.root/result['plan']['artifact_path']).write_bytes(b'{}')
        with self.assertRaises(ValidationError): self.run_plan()
        self.assertEqual(1,self.calls)

    def test_interruption_after_write_recovers(self):
        persist=publication.persist
        def interrupted(root,path,data):
            receipt=persist(root,path,data)
            if path.startswith('artifacts/learning-plan/'):
                raise OSError('synthetic interrupted acknowledgement')
            return receipt
        with patch.object(publication,'persist',interrupted), self.assertRaises(OSError): self.run_plan()
        self.run_plan()
        self.assertEqual(1,self.calls)

    def test_standalone_schema(self):
        from jsonschema import Draft202012Validator
        result=self.run_plan()
        record=json.loads(publication.read_published(self.f.a02.root,result['plan']['artifact_path']))
        Draft202012Validator(plan.SCHEMA).validate(record)
        record['draft']['method']['status']='established'
        with self.assertRaises(ValidationError): Draft202012Validator(plan.SCHEMA).validate(record)

    def test_path_traversal(self):
        self.source['profile']['artifact_path']='artifacts/../outside.json'
        with self.assertRaises((Rejected,ValidationError,OSError)): self.run_plan()
        self.assertEqual(0,self.calls)

    def test_owner_substitution(self):
        self.source['binding']['learner_id']='unknown'
        with self.assertRaises(Rejected): self.run_plan()
        self.assertEqual(0,self.calls)

    def test_changed_budget_has_distinct_publication(self):
        first=self.run_plan()
        self.budget['authorization_id']='synthetic-budget-revision'
        self.budget['minutes']=25
        second=self.run_plan()
        self.assertNotEqual(first['plan']['artifact_path'],second['plan']['artifact_path'])
        self.assertEqual(2,self.calls)

    def test_profile_source_must_be_verified_publication(self):
        record=json.loads(publication.read_published(self.f.a02.root,self.source['profile']['artifact_path']))
        record['analysis']['observed_performance'][0]['text']='Substituted profile interpretation'
        data=encode(record)
        ref={'artifact_path':'artifacts/substituted-profile.json','artifact_sha256':sha(data)}
        publication.persist(self.f.a02.root,ref['artifact_path'],data)
        self.source['profile']=ref
        with self.assertRaisesRegex(Rejected,'E_PLAN_PROFILE_BINDING'): self.run_plan()
        self.assertEqual(0,self.calls)
