"""Explicitly synthetic A02/A06 fixtures; no Lab evidence or semantic model calls."""
from copy import deepcopy
import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'assessment'))
import test_multi_unit_diagnostic as multi_fixture
from contracts.learner_profile import profile
from contracts.extraction.contract import Rejected, encode, sha
from contracts.curriculum import publication
from jsonschema import ValidationError
from test_diagnostic import example

class ProfileTests(unittest.TestCase):
    def setUp(self):
        fixture = multi_fixture.MultiUnitDiagnosticTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.f = fixture
        d = fixture.fresh()
        assessment = d.freeze(fixture.plan)
        receipt = d.submit({**d.base, 'assessment_sha256': sha(encode(assessment)), 'answers': example.ANSWERS})
        self.h = d.complete(fixture.judge, receipt['artifact_sha256'])
        self.calls = 0

    def analyze(self, result, evidence):
        self.calls += 1
        return {k:[{'text':'Synthetic provisional hypothesis' if k == 'provisional_hypotheses' else 'Synthetic evidence limitation or observation',
                    'support':[{'artifact':'result', 'pointer':'/items/0'}]}] for k in profile.CATEGORIES}

    def run_profile(self, analyze=None):
        return profile.complete(self.f.a02.root, lambda:self.f.a02.registry,
                                'synthetic-operator', self.h, analyze or self.analyze)

    def test_generation_preservation_recovery_and_a04(self):
        handoff = self.run_profile()
        profile.validate_schema(handoff, 'handoff')
        data = publication.read_published(self.f.a02.root, handoff['profile']['artifact_path'])
        self.assertEqual(sha(data), handoff['profile']['artifact_sha256'])
        import json
        record = json.loads(data)
        self.assertEqual(record['original_result']['items'], record['original_evidence']['observations'])
        self.assertEqual(3, record['original_result']['earned'])
        self.assertEqual(set(profile.CATEGORIES), set(record['analysis']))
        self.assertEqual(handoff, self.run_profile())
        self.assertEqual(1, self.calls)
        with self.assertRaises(Rejected):
            publication.persist(self.f.a02.root, handoff['profile']['artifact_path'], b'{}')

    def test_invalid_handoff_schema(self):
        self.h['event']='Other'
        with self.assertRaises(ValidationError): self.run_profile()

    def test_invalid_digest(self):
        self.h['result']['artifact_sha256']='0'*64
        with self.assertRaises(Rejected): self.run_profile()

    def test_invalid_reference(self):
        self.h['result']['artifact_path']='../outside.json'
        with self.assertRaises((Rejected, ValidationError, OSError)): self.run_profile()

    def test_unauthorized_owner_and_goal(self):
        for field in ('learner_id','goal_id'):
            with self.subTest(field=field):
                original=self.h['binding'][field]
                self.h['binding'][field]='unknown'
                with self.assertRaises(Rejected): self.run_profile()
                self.h['binding'][field]=original
        self.assertEqual(0,self.calls)

    def test_revoked_read_and_replay(self):
        self.run_profile()
        self.f.a02.registry['grants'][0]['state']='revoked'
        with self.assertRaises(Rejected): self.run_profile()
        self.assertEqual(1,self.calls)

    def test_revoked_before_persistence(self):
        def analyze(r,e):
            answer=self.analyze(r,e)
            self.f.a02.registry['grants'][0]['state']='revoked'
            return answer
        with self.assertRaises(Rejected): self.run_profile(analyze)

    def test_invalid_analysis_schema(self):
        with self.assertRaises(ValidationError): self.run_profile(lambda r,e:{})

    def test_unsupported_observation_and_hypothesis(self):
        for category in ('observed_performance','provisional_hypotheses'):
            def analyze(r,e):
                answer=self.analyze(r,e)
                answer[category][0]['support'][0]['pointer']='/items/999'
                return answer
            with self.assertRaises(Rejected): self.run_profile(analyze)

    def test_inconsistent_evidence(self):
        import json
        ref=self.h['competency_evidence']
        evidence=json.loads(publication.read_published(self.f.a02.root,ref['artifact_path']))
        evidence['observations'][0]['earned']=0
        data=encode(evidence)
        ref.update(artifact_path='artifacts/synthetic-inconsistent.json',artifact_sha256=sha(data))
        publication.persist(self.f.a02.root,ref['artifact_path'],data)
        with self.assertRaises(Rejected): self.run_profile()

    def test_revoked_processing(self):
        grant=self.f.a02.registry['grants'][0]
        grant['operations']=[op for op in grant['operations'] if op != 'learner.process']
        with self.assertRaises(Rejected): self.run_profile()
        self.assertEqual(0,self.calls)

    def test_invalid_artifact_schema(self):
        data=encode({'contract_version':'0.3.0'})
        ref=self.h['result']
        ref.update(artifact_path='artifacts/synthetic-invalid.json',artifact_sha256=sha(data))
        publication.persist(self.f.a02.root,ref['artifact_path'],data)
        with self.assertRaises(ValidationError): self.run_profile()

    def test_corrupted_profile_stops_without_semantics(self):
        handoff=self.run_profile()
        path=self.f.a02.root / handoff['profile']['artifact_path']
        path.write_bytes(b'{}')
        with self.assertRaises(ValidationError): self.run_profile()
        self.assertEqual(1,self.calls)
