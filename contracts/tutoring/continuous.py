"""A05 continuous sessions. Native callers own delivery, clocks and identity."""
from copy import deepcopy
from pathlib import Path

from . import session
from ..curriculum import multi_unit, publication
from ..extraction.contract import decode, encode, require, sha
from ..identity import authorization

VERSION = '0.2.0'
EXPOSURE = ('explanation', 'worked_example', 'participation_request', 'feedback', 'adaptation')
TUTOR = EXPOSURE + ('activity_completed', 'completion')
TIMES = ('elapsed_seconds', 'active_seconds', 'waiting_seconds')
INSTRUCTIONS = Path(__file__).resolve().parents[2] / 'agents/a05-personalized-tutor/skills/tutor-session/CONTINUOUS-TURN.md'


class Session:
    def __init__(self, delivery, execution, current_execution, external_response):
        session.validate(execution, 'execution')
        self.delivery = delivery
        self.execution = deepcopy(execution)
        self.current_execution = current_execution
        self.external_response = external_response
        self.prefix = f'artifacts/tutoring/{VERSION}/{sha(encode(execution))}'

    def guard(self, operation, effect):
        binding = self.execution['binding']
        request = {**binding, 'principal_id': self.delivery.principal, 'operation': operation}
        return authorization.guarded(self.delivery.registry, request, binding, effect)

    def verify(self):
        require(self.current_execution() == self.execution, 'E_SESSION_EXECUTION_REVOKED')
        source, record, documents = self.delivery.load(self.execution['plan'])
        require(source['binding'] == self.execution['binding'], 'E_SESSION_OWNER')
        draft = record['adaptation']
        intervention = draft['intervention']
        require(draft['decision'] != 'defer' and intervention is not None, 'E_SESSION_NO_INTERVENTION')
        authority = record['authority']
        require(authority['binding'] == source['binding'] and draft['decision'] in authority['allowed_decisions']
                and authority['intervention_allowed'], 'E_SESSION_AUTHORITY')
        require(sum(a['minutes'] for a in intervention['activities']) == intervention['minutes']
                <= self.execution['minutes'] <= authority['minutes'], 'E_SESSION_BUDGET')
        curriculum = documents[record['curriculum']['artifact_path']]
        units = {u['reference']['artifact_sha256']: u for u in curriculum['units']}
        priorities = {p['objective_id']: p for p in draft['priorities']}
        for activity in intervention['activities']:
            objective = activity['objective_id']
            coverage = curriculum['assessments'].get(objective)
            require(objective in priorities and coverage and coverage['contribution'] is not None
                    and activity['knowledge'], 'E_SESSION_COVERAGE')
            for ref in activity['knowledge']:
                unit = units.get(ref['artifact_sha256'])
                require(unit and ref in priorities[objective]['knowledge'] and
                        ref['artifact_sha256'] in coverage['supporting_units'] and
                        all(unit['reference'][k] == v for k, v in ref.items()) and
                        sha(encode(documents[ref['artifact_path']])) == ref['artifact_sha256'], 'E_SESSION_KNOWLEDGE')
        upstream = documents[record['source']['custody']['receipt']['artifact_path']]
        assignment = documents[documents[upstream['handoff']['result']['artifact_path']]['assignment']['artifact_path']]
        multi_unit.authorize_reuse(self.delivery.registry, {**source['binding'],
            'principal_id': self.delivery.principal, 'operation': 'context.read'},
            assignment['curriculum_authorization']['units'])
        return source, intervention['activities'], curriculum, documents

    def initial(self, source):
        return dict(contract_version=VERSION, agent_id='A05', source=source, execution=self.execution,
                    revision=0, previous=None, status='active', turns=[])

    def path(self, revision):
        return f'{self.prefix}/{revision}.json'

    def persist(self, path, value):
        self.verify()
        receipt = self.guard('artifact.persist',
                             lambda: publication.persist(self.delivery.root, path, encode(value)))
        return {k: receipt[k] for k in ('artifact_path', 'artifact_sha256')}

    def start(self):
        source, *_ = self.verify()
        return self.persist(self.path(0), self.initial(source))

    def _recover(self, reference, context):
        chain = []
        cursor = reference
        while cursor is not None:
            data = self.guard('context.read', lambda: publication.read_published(
                self.delivery.root, cursor['artifact_path']))
            require(sha(data) == cursor['artifact_sha256'], 'E_SESSION_DIGEST')
            record = decode(data, publication.MAX_BYTES)
            require(cursor['artifact_path'] == self.path(record['revision']) and
                    (not chain or record['revision'] == chain[-1][1]['revision'] - 1), 'E_SESSION_PATH')
            chain.append((cursor, record))
            cursor = record['previous']
        prior_ref, prior = chain.pop()
        require(prior == self.initial(context[0]), 'E_SESSION_INITIAL')
        for cursor, record in reversed(chain):
            require(record == self.transition(prior_ref, prior, record['turns'][-1], context[1]),
                    'E_SESSION_PROGRESSION')
            prior_ref, prior = cursor, record
        return prior

    def recover(self, reference):
        return self._recover(reference, self.verify())

    @staticmethod
    def remaining(record, activities):
        completed = {t['activity'] for t in record['turns'] if t['kind'] == 'activity_completed'}
        return [i for i in range(len(activities)) if i not in completed]

    def transition(self, reference, prior, turn, activities, preparing=False):
        common = {k: v for k, v in turn.items() if k not in ('active_seconds', 'waiting_seconds', 'event_id')}
        kind = turn['kind']
        resuming = kind == 'resumption'
        session.validate({**common, 'kind': 'interruption'} if resuming else common, 'turn')
        waiting = prior['status'] == 'waiting-for-response'
        if resuming:
            require(prior['status'] == 'interrupted', 'E_SESSION_NOT_INTERRUPTED')
            last_exchange = next((t['kind'] for t in reversed(prior['turns'])
                                  if t['kind'] in ('participation_request', 'learner_response')), None)
            waiting = last_exchange == 'participation_request'
        else:
            require(prior['status'] in ('active', 'waiting-for-response'), 'E_SESSION_CLOSED')
            require(kind == 'interruption' or waiting == (kind == 'learner_response'), 'E_SESSION_WAITING')
        require((preparing and turn['event_id'] is None) or
                (isinstance(turn['event_id'], str) and turn['event_id'] and
                 all(t['event_id'] != turn['event_id'] for t in prior['turns'])), 'E_SESSION_EVENT')
        pending = self.remaining(prior, activities)
        index = pending[0] if pending else len(activities) - 1
        require(turn['activity'] == index and (pending or kind in ('completion', 'interruption', 'resumption')),
                'E_SESSION_ACTIVITY')
        require(all(r in activities[index]['knowledge'] for r in turn['knowledge']), 'E_SESSION_KNOWLEDGE')
        if kind in EXPOSURE:
            require(turn['knowledge'], 'E_SESSION_KNOWLEDGE_REQUIRED')
        if kind in ('feedback', 'activity_completed'):
            require(any(t['kind'] == 'learner_response' and t['activity'] == index for t in prior['turns']),
                    'E_SESSION_PARTICIPATION')
        require(all(i < len(prior['turns']) for o in turn['observations'] for i in o['basis_turns']),
                'E_SESSION_EVIDENCE')
        require(kind != 'completion' or not pending, 'E_SESSION_INCOMPLETE')
        for field in TIMES:
            value = turn[field]
            known = [t[field] for t in prior['turns'] if t[field] is not None]
            require(value is None or (type(value) is int and value >= (known[-1] if known else 0)),
                    'E_SESSION_TIME')
        elapsed, active, wait = (turn[k] for k in TIMES)
        require(elapsed is not None or kind == 'interruption' or preparing, 'E_SESSION_TIME_UNKNOWN')
        require(None in (elapsed, active, wait) or active + wait <= elapsed, 'E_SESSION_TIME_TOTAL')
        if kind != 'interruption':
            limit = self.execution['minutes'] * 60
            require((preparing and elapsed is None) or
                    (elapsed <= limit and (elapsed < limit or kind == 'completion')), 'E_SESSION_TIME_EXCEEDED')
            last = {key: next((t[key] for t in reversed(prior['turns']) if t[key] is not None), None)
                    for key in TIMES}
            if resuming and active is not None and prior['turns'][-1]['active_seconds'] is not None:
                require(active == last['active_seconds'], 'E_SESSION_ACTIVE_TIME')
            previous_times = tuple(prior['turns'][-1][key] for key in TIMES) if prior['turns'] else ()
            if None not in (active, wait, elapsed, *previous_times) and len(previous_times) == len(TIMES):
                require(active - last['active_seconds'] + wait - last['waiting_seconds']
                        <= elapsed - last['elapsed_seconds'], 'E_SESSION_TIME_INTERVAL')
            prior_turn = prior['turns'][-1] if prior['turns'] else {}
            if wait is not None and prior_turn.get('waiting_seconds') is not None:
                require(wait == last['waiting_seconds'] or waiting, 'E_SESSION_WAIT_TIME')
            if waiting and active is not None and prior_turn.get('active_seconds') is not None:
                require(active == last['active_seconds'], 'E_SESSION_ACTIVE_TIME')
        status = {'participation_request': 'waiting-for-response', 'completion': 'completed',
                  'interruption': 'interrupted'}.get(kind, 'active')
        if resuming and waiting:
            status = 'waiting-for-response'
        return {**prior, 'previous': reference, 'revision': prior['revision'] + 1,
                'status': status, 'turns': prior['turns'] + [deepcopy(turn)]}

    def prepare(self, reference):
        context = self.verify()
        record = self._recover(reference, context)
        if record['status'] != 'active':
            return {'status': record['status'], 'checkpoint': reference}
        _, activities, curriculum, documents = context
        schema = deepcopy(session.SCHEMA['$defs']['turn'])
        for key in ('elapsed_seconds', 'time_source'):
            del schema['properties'][key]
            schema['required'].remove(key)
        schema['properties']['kind'] = {'enum': list(TUTOR)}
        refs = {r['artifact_path'] for a in activities for r in a['knowledge']}
        packet = dict(stage='adaptive-tutoring-turn', instructions=INSTRUCTIONS.read_text(),
                      checkpoint=reference, record=record, activities=activities, curriculum=curriculum,
                      knowledge={p: documents[p] for p in sorted(refs)}, output_schema=schema)
        return self.guard('learner.process', lambda: dict(packet=packet, packet_sha256=sha(encode(packet))))

    def _record(self, reference, content, timing, event_id):
        context = self.verify()
        prior = self._recover(reference, context)
        require(set(timing) == {*TIMES, 'time_source'}, 'E_SESSION_TIME_FIELDS')
        turn = {**deepcopy(content), **deepcopy(timing), 'event_id': event_id}
        record = self.guard('learner.process',
                            lambda: self.transition(reference, prior, turn, context[1]))
        return self.persist(self.path(record['revision']), record)

    def tutor_turn(self, reference, response, timing, delivered_event_id):
        from jsonschema import Draft202012Validator
        prepared = self.prepare(reference)
        require('packet' in prepared and set(response) == {'packet_sha256', 'turn'} and
                response['packet_sha256'] == prepared['packet_sha256'], 'E_SESSION_PACKET')
        Draft202012Validator(prepared['packet']['output_schema']).validate(response['turn'])
        return self._record(reference, response['turn'], timing, delivered_event_id)

    def _validate_output(self, value):
        from jsonschema import Draft202012Validator
        require(value['execution'] == self.execution and
                isinstance(value['conversation_session_id'], str) and value['conversation_session_id'],
                'E_SESSION_OUTPUT_OWNER')
        prepared = self.prepare(value['predecessor'])
        require('packet' in prepared and value['response']['packet_sha256'] == prepared['packet_sha256']
                and value['input_sha256'] == sha(encode(prepared))
                and set(value['response']) == {'packet_sha256', 'turn'}, 'E_SESSION_PACKET')
        content = value['response']['turn']
        Draft202012Validator(prepared['packet']['output_schema']).validate(content)
        require(content['kind'] in EXPOSURE, 'E_SESSION_OUTPUT_KIND')
        require(set(value['timing']) == {*TIMES, 'time_source'}, 'E_SESSION_TIME_FIELDS')
        context = self.verify()
        # Validate progression without asserting or publishing a delivery event.
        self.transition(value['predecessor'], self._recover(value['predecessor'], context),
                        {**content, **value['timing'], 'event_id': None}, context[1], preparing=True)
        return value

    def prepare_output(self, reference, response, timing, conversation_session_id):
        """Durable A05 semantics; no exposure, delivery or waiting checkpoint yet."""
        prepared = self.prepare(reference)
        value = dict(kind='prepared-tutor-output', execution=self.execution, predecessor=reference,
                     conversation_session_id=conversation_session_id, input_sha256=sha(encode(prepared)),
                     response=deepcopy(response), timing=deepcopy(timing))
        self.guard('learner.process', lambda: self._validate_output(value))
        # One semantic output per predecessor; retries recover the same bytes.
        return self.persist(reference['artifact_path'] + '.prepared.json', value)

    def recover_output(self, reference):
        data = self.guard('context.read', lambda: publication.read_published(
            self.delivery.root, reference['artifact_path']))
        require(sha(data) == reference['artifact_sha256'], 'E_SESSION_DIGEST')
        value = decode(data, publication.MAX_BYTES)
        require(value['kind'] == 'prepared-tutor-output' and reference['artifact_path'] ==
                value['predecessor']['artifact_path'] + '.prepared.json', 'E_SESSION_PATH')
        return self.guard('learner.process', lambda: self._validate_output(value))

    def finalize_output(self, reference, delivered_event_id, timing):
        """Trusted delivery adapter supplies actual evidence after dispatch; replay is immutable."""
        value = self.recover_output(reference)
        return self._record(value['predecessor'], value['response']['turn'],
                            timing, delivered_event_id)

    def learner_turn(self, reference):
        context = self.verify()
        prior = self._recover(reference, context)
        require(prior['status'] == 'waiting-for-response', 'E_SESSION_WAITING')
        event = self.guard('learner.process', lambda: self.external_response(reference))
        require(isinstance(event, dict) and event['checkpoint'] == reference and
                event['binding'] == self.execution['binding'], 'E_EXTERNAL_SUBMISSION')
        turn = dict(kind='learner_response', activity=prior['turns'][-1]['activity'],
                    text=event['text'], knowledge=[], observations=[])
        return self._record(reference, turn, event['timing'], event['event_id'])

    def interrupt(self, reference, reason, timing, event_id):
        context = self.verify()
        prior = self._recover(reference, context)
        pending = self.remaining(prior, context[1])
        turn = dict(kind='interruption', activity=pending[0] if pending else len(context[1])-1,
                    text=reason, knowledge=[], observations=[])
        return self._record(reference, turn, timing, event_id)

    def resume(self, reference, reason, timing, event_id):
        """Record an operator resumption without losing an outstanding prompt."""
        context = self.verify()
        prior = self._recover(reference, context)
        pending = self.remaining(prior, context[1])
        turn = dict(kind='resumption', activity=pending[0] if pending else len(context[1])-1,
                    text=reason, knowledge=[], observations=[])
        return self._record(reference, turn, timing, event_id)

    def report(self, reference):
        context = self.verify()
        record = self._recover(reference, context)
        require(record['status'] in ('completed', 'interrupted'), 'E_SESSION_ACTIVE')
        turns = record['turns']
        remaining = self.remaining(record, context[1])
        time = {k: turns[-1][k] for k in TIMES}
        time['unclassified_seconds'] = (None if None in time.values() else
                                        time['elapsed_seconds'] - time['active_seconds'] - time['waiting_seconds'])
        result = dict(contract_version=VERSION, agent_id='A05', binding=self.execution['binding'],
                      session=reference, plan=record['source']['plan'], record=record,
                      exposure=[dict(turn=i, objective_id=context[1][t['activity']]['objective_id'],
                                     knowledge=t['knowledge']) for i, t in enumerate(turns)
                                if t['kind'] in EXPOSURE],
                      remaining_activities=[context[1][i] for i in remaining],
                      curriculum_assessments=context[2]['assessments'],
                      remaining_observations=[o for t in turns for o in t['observations']],
                      time=time, assessment='formative_only',
                      effectiveness='not_established')
        report = self.persist(self.path(record['revision']) + '.report.json', result)
        return dict(contract_version=VERSION, agent_id='A05', event='LearningSessionCompleted',
                    binding=self.execution['binding'], report=report, plan=result['plan'],
                    status=record['status'])
