import json
from copy import deepcopy
from pathlib import Path
import unittest
from contracts.identity import authorization as a
from contracts.extraction.contract import Rejected
from jsonschema import ValidationError

class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads(Path(__file__).with_name('fixtures').joinpath('registry.json').read_text())
        self.request = dict(contract_version='0.1.0', principal_id='synthetic-operator', learner_id='synthetic-a', goal_id='ai901-a', operation='context.read')
        self.binding = a.authorize(self.registry, self.request)
        self.calls = []

    def check_denied(self):
        with self.assertRaises((Rejected, ValidationError)):
            a.guarded(lambda: self.registry, self.request, self.binding, lambda: self.calls.append(True))
        self.assertEqual(self.calls, [])

    def test_valid_read_and_process(self):
        for operation in ['context.read', 'learner.process']:
            self.request['operation'] = operation
            self.assertEqual(a.guarded(lambda: self.registry, self.request, self.binding, lambda: 42), 42)

    def test_missing_and_ambiguous(self):
        for table in ['learners', 'goals', 'grants']:
            original = deepcopy(self.registry)
            self.registry[table] = []
            self.check_denied()
            self.registry = deepcopy(original)
            self.registry[table].append(deepcopy(self.registry[table][0]))
            self.check_denied()
            self.registry = original

    def test_all_inactive_states(self):
        for table in ['learners', 'goals', 'grants']:
            for state in ['unresolved', 'ambiguous', 'suspended', 'revoked']:
                self.registry[table][0]['state'] = state
                self.check_denied()
            self.registry[table][0]['state'] = 'active'

    def test_identity_0_2_supports_completed_goals_and_keeps_0_1_historical(self):
        newer = deepcopy(self.registry)
        newer['contract_version'] = '0.2.0'
        newer['revision'] += 1
        newer['goals'].append(dict(goal_id='new-goal', learner_id='synthetic-a',
                                   state='active', title='Another synthetic goal'))
        newer['grants'].append(dict(principal_id='synthetic-operator', learner_id='synthetic-a',
            goal_id='new-goal', state='active', operations=['context.read']))
        a.validate(newer, 'registry')
        request = dict(self.request, goal_id='new-goal')
        request['contract_version'] = '0.1.0'
        a.authorize(newer, request)
        completed = deepcopy(newer)
        completed['goals'][-1]['state'] = 'completed'
        a.validate(completed, 'registry')
        with self.assertRaises(Rejected):
            a.authorize(completed, request)
        with self.assertRaises(ValidationError):
            a.validate(dict(self.registry, goals=[dict(self.registry['goals'][0], state='completed')]),
                       'registry')

    def test_cross_learner(self):
        self.request['goal_id'] = 'ai901-b'
        self.check_denied()

    def test_cross_resource(self):
        self.binding['learner_id'] = 'synthetic-b'
        self.check_denied()

    def test_goal_not_granted(self):
        self.request['goal_id'] = 'practice-a'
        self.registry['grants'] = self.registry['grants'][:1]
        self.check_denied()

    def test_missing_goal_and_unknown_principal(self):
        del self.request['goal_id']
        self.check_denied()
        self.request['goal_id'] = 'ai901-a'
        self.request['principal_id'] = 'untrusted'
        self.check_denied()

    def test_operation_denied(self):
        self.registry['grants'][0]['operations'] = ['knowledge.reuse']
        self.check_denied()

    def test_persistence_rechecks_current_state(self):
        self.request['operation'] = 'artifact.persist'
        envelope = dict(contract_version='0.1.0', binding=self.binding, artifact_type='assessment', payload={'synthetic': True})
        a.persist(lambda: self.registry, self.request, envelope, self.calls.append)
        self.assertEqual(len(self.calls), 1)
        self.registry['grants'][0]['state'] = 'revoked'
        with self.assertRaises(Rejected):
            a.persist(lambda: self.registry, self.request, envelope, self.calls.append)
        self.assertEqual(len(self.calls), 1)

    def test_public_reuse_without_learner_information(self):
        ref = dict(contract_version='0.1.0', visibility='public', status='validated', reuse_authorized=True, provenance='https://example.test/public', artifact_sha256='a'*64, applicable_goal_ids=['ai901-a','ai901-b'])
        self.request['operation'] = 'knowledge.reuse'
        first = a.reuse_public(lambda: self.registry, self.request, ref)
        self.request.update(learner_id='synthetic-b', goal_id='ai901-b')
        self.assertEqual(first, a.reuse_public(lambda: self.registry, self.request, ref))
        self.assertEqual(set(first), {'contract_version','provenance','artifact_sha256'})
        for field, value in [('visibility','private'), ('status','raw'), ('reuse_authorized',False), ('applicable_goal_ids',['practice-a']), ('learner_id','synthetic-a')]:
            changed = dict(ref, **{field:value})
            with self.assertRaises((Rejected, ValidationError)):
                a.reuse_public(lambda: self.registry, self.request, changed)

if __name__ == '__main__':
    unittest.main()
