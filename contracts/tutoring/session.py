"""Thin native-interaction persistence boundary; no conversation engine or clock inference."""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from ..learning_plan import plan
from ..curriculum import publication, multi_unit
from ..identity import authorization
from ..extraction.contract import require, encode, decode, sha

SCHEMA = json.loads(Path(__file__).with_name('session-0.1.0.schema.json').read_text())
Draft202012Validator.check_schema(SCHEMA)


def validate(value, definition='session'):
    Draft202012Validator({'$ref':'#/$defs/'+definition, '$defs':SCHEMA['$defs']}).validate(value)


class Session:
    def __init__(self, root, registry, principal, descriptor, curriculum, a02_authorization, inputs, execution):
        self.root, self.registry, self.principal = root, registry, principal
        self.source, self.execution = deepcopy(descriptor), deepcopy(execution)
        self.curriculum, self.a02, self.inputs = deepcopy(curriculum), deepcopy(a02_authorization), deepcopy(inputs)
        validate(self.execution, 'execution')
        self.verify()

    def guard(self, operation, effect):
        binding = self.source['binding']
        request = {**binding, 'principal_id':self.principal, 'operation':operation}
        multi_unit.authorize_reuse(self.registry, request, self.a02['units'])
        return authorization.guarded(self.registry, request, binding, effect)

    def read(self, ref):
        data = self.guard('context.read', lambda:publication.read_published(self.root, ref['artifact_path']))
        require(sha(data) == ref['artifact_sha256'], 'E_SESSION_DIGEST')
        return decode(data, publication.MAX_BYTES)

    def verify(self):
        plan.validate(self.source, 'handoff')
        require(self.execution['plan'] == self.source['plan'], 'E_SESSION_EXECUTION_PLAN')
        record = self.read(self.source['plan'])
        plan.validate(record)
        require(self.execution['binding'] == self.source['binding'] == record['binding'], 'E_SESSION_OWNER')
        def missing(*_):
            require(False, 'E_SESSION_PLAN_MISSING')
        recovered = plan.complete(self.root, self.registry, self.principal, record['source'], self.curriculum,
                                  self.a02, self.inputs, record['budget'], missing)
        require(recovered == self.source, 'E_SESSION_PLAN_BINDING')
        require(record['draft']['session']['minutes'] <= self.execution['minutes'] <= record['budget']['minutes'], 'E_SESSION_BUDGET')
        self.activities = record['draft']['session']['activities']

    def path(self, revision):
        return f"artifacts/tutoring/0.1.0/{sha(encode(self.execution))}/{revision}.json"

    def save(self, record):
        validate(record)
        self.verify()
        receipt = self.guard('artifact.persist', lambda:publication.persist(self.root, self.path(record['revision']), encode(record)))
        return {k:receipt[k] for k in ('artifact_path','artifact_sha256')}

    def start(self):
        return self.save(dict(contract_version='0.1.0', agent_id='A05', binding=self.source['binding'], source=self.source,
                              execution=self.execution, revision=0, previous=None, status='active', turns=[]))

    def recover(self, reference):
        # Verify the exact plan and current authorization at both ends of a
        # recovery. Historical revisions share this immutable execution, so
        # repeating the full upstream verification for every revision makes
        # recovery quadratic in schema work without adding a distinct binding.
        self.verify()
        record = self._recover_chain(reference)
        self.verify()
        return record

    def _recover_chain(self, reference):
        record = self.read(reference)
        validate(record)
        require(record['source'] == self.source and record['execution'] == self.execution, 'E_SESSION_BINDING')
        require(reference['artifact_path'] == self.path(record['revision']), 'E_SESSION_PATH')
        if record['revision'] == 0:
            require(record['previous'] is None and record['turns'] == [] and record['status'] == 'active', 'E_SESSION_INITIAL')
        else:
            prior = self._recover_chain(record['previous'])
            expected = self.transition(prior, record['turns'][-1], record['previous'])
            require(record == expected, 'E_SESSION_PROGRESSION')
        return record

    def transition(self, prior, turn, reference):
        validate(turn, 'turn')
        require(prior['status'] == 'active', 'E_SESSION_CLOSED')
        turns = prior['turns']; kind = turn['kind']; index = turn['activity']
        done = {t['activity'] for t in turns if t['kind'] == 'activity_completed'}
        pending = [i for i in range(len(self.activities)) if i not in done]
        require(index == (pending[0] if pending else len(self.activities)-1), 'E_SESSION_ACTIVITY')
        terminal = kind in ('completion','interruption')
        require(pending or terminal, 'E_SESSION_FINISHED_ACTIVITIES')
        require(all(r in self.activities[index]['knowledge'] for r in turn['knowledge']), 'E_SESSION_KNOWLEDGE')
        if kind in ('explanation','worked_example','adaptation','feedback'):
            require(turn['knowledge'], 'E_SESSION_KNOWLEDGE_REQUIRED')
        if kind == 'learner_response':
            require(turns and turns[-1]['kind'] == 'participation_request', 'E_SESSION_RESPONSE')
        if kind == 'feedback':
            require(any(t['kind']=='learner_response' and t['activity']==index for t in turns), 'E_SESSION_FEEDBACK')
        if kind == 'activity_completed':
            require(any(t['kind']=='learner_response' and t['activity']==index for t in turns), 'E_SESSION_PARTICIPATION')
        for obs in turn['observations']:
            require(all(i < len(turns) for i in obs['basis_turns']), 'E_SESSION_EVIDENCE')
        elapsed = turn['elapsed_seconds']
        known = [t['elapsed_seconds'] for t in turns if t['elapsed_seconds'] is not None]
        require(elapsed is not None or kind == 'interruption', 'E_SESSION_TIME_UNKNOWN')
        if elapsed is not None:
            require(not known or elapsed >= known[-1], 'E_SESSION_TIME_REVERSED')
            require(elapsed <= self.execution['minutes']*60 or kind == 'interruption', 'E_SESSION_TIME_EXCEEDED')
            require(elapsed < self.execution['minutes']*60 or terminal, 'E_SESSION_TIME_EXHAUSTED')
        if kind == 'completion': require(not pending, 'E_SESSION_INCOMPLETE')
        return {**deepcopy(prior), 'revision':prior['revision']+1,'previous':deepcopy(reference),
                'status':{'completion':'completed','interruption':'interrupted'}.get(kind,'active'), 'turns':turns+[deepcopy(turn)]}

    def advance(self, reference, turn):
        prior = self.recover(reference)
        record = self.guard('learner.process', lambda:self.transition(prior, deepcopy(turn), reference))
        return self.save(record)

    def report(self, reference, remaining_gaps, experiment_observations):
        record = self.recover(reference)
        require(record['status'] != 'active', 'E_SESSION_ACTIVE')
        completed = sorted({t['activity'] for t in record['turns'] if t['kind']=='activity_completed'})
        knowledge = []
        for a in self.activities:
            for r in a['knowledge']:
                if r not in knowledge: knowledge.append(r)
        result = dict(contract_version='0.1.0',agent_id='A05',binding=self.source['binding'],session=reference,
                      record=record,knowledge=knowledge,completed_activities=completed,
                      incomplete_activities=[i for i in range(len(self.activities)) if i not in completed],
                      remaining_gaps=deepcopy(remaining_gaps),experiment_observations=deepcopy(experiment_observations),
                      effectiveness='not_established',assessment='formative_only')
        validate(result, 'report')
        self.verify()
        receipt = self.guard('artifact.persist', lambda:publication.persist(self.root, self.path(record['revision'])+'.report.json', encode(result)))
        handoff = dict(contract_version='0.1.0',agent_id='A05',event='LearningSessionCompleted',binding=self.source['binding'],
                       report={k:receipt[k] for k in ('artifact_path','artifact_sha256')},status=record['status'],consumers=['A03','A06'])
        validate(handoff,'completed_handoff')
        return handoff
