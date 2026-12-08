"""A00 durable boundary for authenticated native adapters. Performs no native calls."""
from copy import deepcopy
from datetime import datetime
from uuid import uuid4

from ..assessment import prospective
from ..curriculum import publication
from ..extraction.contract import decode, encode, require, sha
from ..identity import authorization
from ..research.persistence import publish_bytes

TASKS = {
    'tutor': ('A05', 'tutoring'),
    'generate': ('A06', 'assessment'),
    'select': ('A06', 'assessment'),
    'grade': ('A06', 'assessment'),
    'analyse': ('A03', 'analysis'),
    'adapt': ('A04', 'strategy'),
    'explore': ('A01', 'curriculum'),
    'curriculum': ('A02', 'curriculum'),
}
NEXT = dict(generate='select', select='assessment-question', grade='analyse',
            analyse='adapt', adapt='completed', explore='curriculum', curriculum='blocked')
MESSAGES = {'tutor-question': ('tutor', 'tutoring'),
            'tutor-message': ('tutor', 'tutoring'),
            'assessment-question': ('grade', 'assessment')}
ROUTE = ('connection', 'channel', 'thread', 'sender')
SCOPES = {scope for _, scope in TASKS.values()} | {'messaging'}


def digest(value):
    return sha(encode(value))


def instant(value):
    if value is None:
        return None
    require(isinstance(value, str), 'E_CLOCK_FORMAT')
    stamp = datetime.fromisoformat(value[:-1] + '+00:00' if value.endswith('Z') else value)
    require(stamp.utcoffset() is not None, 'E_CLOCK_ZONE')
    return stamp


def interval(start, end):
    if start is None or end is None:
        return None
    seconds = (instant(end) - instant(start)).total_seconds()
    require(seconds >= 0, 'E_CLOCK_ORDER')
    return seconds


class Conversation:
    """One trusted, serialized operator/adapter writer per workspace.

    The writer authenticates registry edits, native receipts and ingress out of
    band. Methods are capability boundaries for that writer, never model tools.
    """

    def __init__(self, root, principal, clock):
        self.root = root
        self.principal = principal
        self.clock = clock

    def _read(self, path):
        data = publication.read_published(self.root, path)
        return decode(data, publication.MAX_BYTES), sha(data)

    def _append(self, prefix, previous, value):
        revision = 0 if previous is None else previous['revision'] + 1
        path = f'{prefix}/{revision}.json'
        data = encode(dict(revision=revision, previous=previous, value=value))
        require(len(data) <= publication.MAX_BYTES, 'E_ARTIFACT_LIMIT')
        # Exclusive publication also rejects identical competing preparations.
        publish_bytes(self.root, path, data)
        return dict(revision=revision, sha256=sha(data))

    def _load(self, prefix, receipt):
        require(type(receipt['revision']) is int and receipt['revision'] >= 0, 'E_CONVERSATION_CHECKPOINT')
        record, checksum = self._read(f"{prefix}/{receipt['revision']}.json")
        require(checksum == receipt['sha256'] and record['revision'] == receipt['revision'],
                'E_CONVERSATION_CHECKPOINT')
        try:
            self._read(f"{prefix}/{record['revision'] + 1}.json")
        except FileNotFoundError:
            return record['value']
        require(False, 'E_STALE_CHECKPOINT')

    def _latest(self, prefix):
        revision = 0
        current = None, None
        while True:
            try:
                record, checksum = self._read(f'{prefix}/{revision}.json')
            except FileNotFoundError:
                return current
            require(record['revision'] == revision and record['previous'] == current[1],
                    'E_CONVERSATION_CHAIN')
            current = record['value'], dict(revision=revision, sha256=checksum)
            revision += 1

    def registry(self):
        return self._latest('artifacts/a00-conversation/registry')

    def _operator_goal_context(self, route, goal_id):
        registry, revision = self.registry()
        require(registry is not None and set(route) == set(ROUTE), 'E_PARTICIPANT_ROUTE')
        participant = authorization.one([p for p in registry['participants']
                                         if all(p[k] == route[k] for k in ROUTE)])
        binding = participant['binding']
        owners = [g for g in registry['identity']['goals'] if g['goal_id'] == goal_id]
        require(len(owners) == 1, 'E_BINDING_UNRESOLVED_OR_AMBIGUOUS')
        owner = owners[0]
        require(owner['learner_id'] == binding['learner_id'], 'E_GOAL_OWNER')
        authorization.one([l for l in registry['identity']['learners']
                           if l['learner_id'] == binding['learner_id']])
        self._require_synthetic(registry['identity'], binding)
        authorization.one([g for g in registry['identity']['grants']
                           if g['principal_id'] == self.principal and
                           g['learner_id'] == binding['learner_id'] and g['goal_id'] == goal_id and
                           'context.read' in g['operations']])
        return registry, participant, owner, revision

    @staticmethod
    def _require_synthetic(identity, binding):
        require(identity.get('contract_version') == '0.2.0', 'E_REAL_DATA_BLOCKED')
        learner = authorization.one([row for row in identity['learners']
                                     if row['learner_id'] == binding['learner_id']])
        require(learner.get('data_class') == 'synthetic', 'E_REAL_DATA_BLOCKED')

    def _append_registry(self, registry, receipt, identity=None, participants=None, grants=None):
        return self.revise_registry(receipt, identity or registry['identity'],
                                    registry['participants'] if participants is None else participants,
                                    registry['grants'] if grants is None else grants)

    def create_goal(self, route, goal_id, title):
        """Add an operator-created goal to the current learner identity registry."""
        registry, participant, _, receipt = self._operator_goal_context(
            route, self._selected_goal(route))
        require(isinstance(goal_id, str) and goal_id and isinstance(title, str) and title,
                'E_GOAL_FIELDS')
        identity = deepcopy(registry['identity'])
        require(all(goal['goal_id'] != goal_id for goal in identity['goals']), 'E_GOAL_EXISTS')
        identity.update(contract_version='0.2.0', revision=identity['revision'] + 1)
        identity['goals'].append(dict(goal_id=goal_id, learner_id=participant['binding']['learner_id'],
                                      state='active', title=title))
        return self._append_registry(registry, receipt, identity=identity)

    def list_goals(self, route):
        registry, participant, _, _ = self._operator_goal_context(route, self._selected_goal(route))
        learner_id = participant['binding']['learner_id']
        visible = {grant['goal_id'] for grant in registry['identity']['grants']
                   if grant['principal_id'] == self.principal and grant['learner_id'] == learner_id
                   and grant['state'] == 'active' and 'context.read' in grant['operations']}
        return deepcopy([goal for goal in registry['identity']['goals']
                         if goal['learner_id'] == learner_id and goal['goal_id'] in visible])

    def _selected_goal(self, route):
        registry, _ = self.registry()
        require(registry is not None, 'E_CONVERSATION_MISSING')
        participant = authorization.one([p for p in registry['participants']
                                         if all(p[k] == route[k] for k in ROUTE)])
        return participant['binding']['goal_id']

    def _change_goal_state(self, route, goal_id, new_state, allowed):
        registry, _, goal, receipt = self._operator_goal_context(route, goal_id)
        require(goal['state'] in allowed, 'E_GOAL_TRANSITION')
        identity = deepcopy(registry['identity'])
        identity.update(contract_version='0.2.0', revision=identity['revision'] + 1)
        next(goal for goal in identity['goals'] if goal['goal_id'] == goal_id)['state'] = new_state
        return self._append_registry(registry, receipt, identity=identity)

    def suspend_goal(self, route, goal_id):
        registry, participant, goal, _ = self._operator_goal_context(route, goal_id)
        require(goal['state'] == 'active', 'E_GOAL_TRANSITION')
        assignments = participant.get('goal_assignments', {participant['binding']['goal_id']:
                            dict(assignment=participant['assignment'], binding=participant['binding'])})
        selected = assignments.get(goal_id)
        if selected:
            current, current_receipt = self._latest(self._prefix(selected['assignment']))
            if current and not current.get('interrupted') and current['stage'] not in ('completed', 'blocked', 'deferred'):
                self.interrupt(route, current_receipt, 'goal suspended')
                registry, _, goal, _ = self._operator_goal_context(route, goal_id)
        return self._change_goal_state(route, goal_id, 'suspended', ('active',))

    def resume_goal(self, route, goal_id):
        registry, _, goal, receipt = self._operator_goal_context(route, goal_id)
        require(goal['state'] == 'suspended', 'E_GOAL_TRANSITION')
        identity = deepcopy(registry['identity'])
        identity.update(contract_version='0.2.0', revision=identity['revision'] + 1)
        next(goal for goal in identity['goals'] if goal['goal_id'] == goal_id)['state'] = 'active'
        return self._append_registry(registry, receipt, identity=identity)

    def complete_goal(self, route, goal_id):
        participant = self._operator_goal_context(route, goal_id)[1]
        assignments = participant.get('goal_assignments', {participant['binding']['goal_id']:
                            dict(assignment=participant['assignment'], binding=participant['binding'])})
        if goal_id in assignments:
            state, _ = self._latest(self._prefix(assignments[goal_id]['assignment']))
            require(state is None or state['stage'] in ('completed', 'blocked', 'deferred'),
                    'E_GOAL_SESSION_ACTIVE')
        return self._change_goal_state(route, goal_id, 'completed', ('active', 'suspended'))

    def _has_active_session(self, learner_id, exclude_assignment=None):
        registry, _ = self.registry()
        seen = set()
        for participant in registry['participants']:
            if participant['binding']['learner_id'] != learner_id:
                continue
            assignments = participant.get('goal_assignments', {participant['binding']['goal_id']:
                                dict(assignment=participant['assignment'], binding=participant['binding'])})
            for entry in assignments.values():
                assignment = entry['assignment']
                if assignment == exclude_assignment or assignment in seen:
                    continue
                seen.add(assignment)
                state, _ = self._latest(self._prefix(assignment))
                if state and not state.get('interrupted') and state['stage'] not in ('completed', 'blocked', 'deferred'):
                    return True
        return False

    def select_goal(self, route, goal_id, assignment):
        """Switch the authenticated route to a goal, checkpointing pending work first."""
        registry, participant, goal, receipt = self._operator_goal_context(route, goal_id)
        require(goal['state'] == 'active', 'E_GOAL_INACTIVE')
        owner_binding = dict(contract_version='0.1.0', learner_id=participant['binding']['learner_id'],
                             goal_id=goal_id)
        authorization.authorize(registry['identity'], {**owner_binding,
                                'principal_id': self.principal, 'operation': 'context.read'})
        require(any(g['assignment'] == assignment and g['participant'] == participant['participant']
                    and g['binding'] == owner_binding and g['state'] == 'active'
                    for g in registry['grants']), 'E_GOAL_ASSIGNMENT_GRANT')
        current_assignment = participant['assignment']
        if self._has_active_session(participant['binding']['learner_id'], current_assignment):
            require(False, 'E_LEARNER_SESSION_ACTIVE')
        current, current_receipt = self._latest(self._prefix(current_assignment))
        suspended = current_receipt
        if current and not current.get('interrupted') and current['stage'] not in ('completed', 'blocked', 'deferred'):
            suspended = self.interrupt(route, current_receipt, 'goal switch')
            registry, participant, goal, receipt = self._operator_goal_context(route, goal_id)
        rows = deepcopy(registry['participants'])
        selected = next(row for row in rows if all(row[k] == route[k] for k in ROUTE))
        assignments = selected.setdefault('goal_assignments', {
            selected['binding']['goal_id']: dict(assignment=selected['assignment'], binding=selected['binding'])})
        existing = assignments.get(goal_id)
        if existing:
            require(existing == dict(assignment=assignment, binding=owner_binding), 'E_GOAL_ASSIGNMENT_CHANGED')
        else:
            assignments[goal_id] = dict(assignment=assignment, binding=owner_binding)
        selected.update(binding=owner_binding, assignment=assignment)
        new_receipt = self._append_registry(registry, receipt, participants=rows)
        return dict(registry_receipt=new_receipt, suspended_checkpoint=suspended,
                    selected_goal=goal_id, assignment=assignment)

    def latest(self, route):
        participant, _, _ = self.resolve(route, 'context.read')
        _, receipt = self._latest(self._prefix(participant['assignment']))
        require(receipt is not None, 'E_CONVERSATION_MISSING')
        return receipt, self.restore(route, receipt)

    def restore_goal(self, route, goal_id, receipt):
        """Recover a goal's checkpoint after the participant selected another goal."""
        registry, participant, goal, _ = self._operator_goal_context(route, goal_id)
        require(goal['state'] == 'active', 'E_GOAL_INACTIVE')
        assignments = participant.get('goal_assignments', {participant['binding']['goal_id']:
                            dict(assignment=participant['assignment'], binding=participant['binding'])})
        entry = assignments.get(goal_id)
        require(entry is not None, 'E_GOAL_ASSIGNMENT_MISSING')
        state = self._load(self._prefix(entry['assignment']), receipt)
        require(state['route'] == route and state['binding'] == entry['binding'] and
                state['assignment'] == entry['assignment'], 'E_GOAL_CHECKPOINT_OWNER')
        self._authorize(state, operation='context.read')
        return state

    def revise_registry(self, previous, identity, participants, grants):
        """Operator replaces the current snapshot explicitly, retaining every revision."""
        authorization.validate(identity, 'registry')
        assignments = []
        for row in participants:
            require(set(row) in ({*ROUTE, 'participant', 'binding', 'assignment', 'state'},
                                  {*ROUTE, 'participant', 'binding', 'assignment', 'state', 'goal_assignments'})
                    and row['state'] in ('active', 'revoked')
                    and all(isinstance(row[k], str) and row[k] for k in (*ROUTE, 'participant', 'assignment')),
                    'E_PARTICIPANT_FIELDS')
            authorization.validate(row['binding'], 'binding')
            mapping = row.get('goal_assignments', {row['binding']['goal_id']:
                           dict(assignment=row['assignment'], binding=row['binding'])})
            require(isinstance(mapping, dict) and row['binding']['goal_id'] in mapping,
                    'E_PARTICIPANT_ASSIGNMENTS')
            for goal_id, entry in mapping.items():
                require(set(entry) == {'assignment', 'binding'} and entry['binding']['goal_id'] == goal_id
                        and entry['binding']['learner_id'] == row['binding']['learner_id']
                        and isinstance(entry['assignment'], str) and entry['assignment'],
                        'E_PARTICIPANT_ASSIGNMENTS')
                authorization.validate(entry['binding'], 'binding')
                owners = [goal for goal in identity['goals'] if goal['goal_id'] == goal_id]
                require(len(owners) == 1 and owners[0]['learner_id'] == entry['binding']['learner_id'],
                        'E_PARTICIPANT_ASSIGNMENTS')
                assignments.append((entry['assignment'], entry['binding'], tuple(row[k] for k in ROUTE)))
        for row in grants:
            require(set(row) == {'assignment', 'participant', 'binding', 'scope', 'resource', 'state'}
                    and row['state'] in ('active', 'revoked') and row['scope'] in SCOPES,
                    'E_CONVERSATION_GRANT')
            authorization.validate(row['binding'], 'binding')
        require(previous == self.registry()[1], 'E_STALE_REGISTRY')
        assignment_routes = {}
        for assignment, binding, route_key in assignments:
            owner = route_key, binding
            require(assignment not in assignment_routes or assignment_routes[assignment] == owner,
                    'E_ASSIGNMENT_REUSED')
            assignment_routes[assignment] = owner
        return self._append('artifacts/a00-conversation/registry', previous,
                            dict(identity=identity, participants=participants, grants=grants))

    def resolve(self, route, operation='learner.process'):
        registry, revision = self.registry()
        require(registry is not None and set(route) == set(ROUTE), 'E_PARTICIPANT_ROUTE')
        participant = authorization.one([p for p in registry['participants']
                                         if all(p[k] == route[k] for k in ROUTE)])
        binding = participant['binding']
        self._require_synthetic(registry['identity'], binding)
        authorization.authorize(registry['identity'],
                                {**binding, 'principal_id': self.principal, 'operation': operation})
        return participant, registry['grants'], revision

    def _authorize(self, state, scope=None, resource=None, operation='learner.process'):
        registry, revision = self.registry()
        require(registry is not None and set(state['route']) == set(ROUTE), 'E_PARTICIPANT_ROUTE')
        participant = authorization.one([p for p in registry['participants']
                                         if all(p[k] == state['route'][k] for k in ROUTE)])
        require(participant['participant'] == state['participant'], 'E_PARTICIPANT_CHANGED')
        self._require_synthetic(registry['identity'], state['binding'])
        assignments = participant.get('goal_assignments', {participant['binding']['goal_id']:
                            dict(assignment=participant['assignment'], binding=participant['binding'])})
        require(assignments.get(state['binding']['goal_id']) ==
                dict(assignment=state['assignment'], binding=state['binding']), 'E_PARTICIPANT_CHANGED')
        authorization.authorize(registry['identity'], {**state['binding'],
                                'principal_id': self.principal, 'operation': operation})
        grants = registry['grants']
        if scope is not None:
            keys = ('assignment', 'participant', 'binding')
            authorization.one([g for g in grants if g['scope'] == scope and
                               g['resource'] == resource and all(g[k] == state[k] for k in keys)])
        return revision

    @staticmethod
    def _prefix(assignment):
        return f'artifacts/a00-conversation/assignments/{digest(assignment)}'

    def _save(self, state, previous):
        state['registry_revision'] = self._authorize(state, operation='artifact.persist')
        return self._append(self._prefix(state['assignment']), previous, state)

    def restore(self, route, receipt):
        participant, _, _ = self.resolve(route, 'context.read')
        state = self._load(self._prefix(participant['assignment']), receipt)
        require(state['route'] == route, 'E_PARTICIPANT_CHANGED')
        self._authorize(state, operation='context.read')
        return state

    def start(self, route, delivery, plan, minutes):
        participant, _, _ = self.resolve(route)
        source, record, _ = delivery.load(plan)
        require(source['binding'] == participant['binding'], 'E_CONVERSATION_OWNER')
        adaptation = record['adaptation']
        intervention = adaptation['intervention']
        deferred = adaptation['decision'] == 'defer' or intervention is None
        require(deferred or (type(minutes) is int and
                intervention['minutes'] <= minutes <= record['authority']['minutes']),
                'E_CONVERSATION_BUDGET')
        require(not self._has_active_session(participant['binding']['learner_id'],
                                             participant['assignment']),
                'E_LEARNER_SESSION_ACTIVE')
        _, existing = self._latest(self._prefix(participant['assignment']))
        require(existing is None, 'E_SESSION_ALREADY_EXISTS')
        state = dict(assignment=participant['assignment'], participant=participant['participant'],
                     binding=participant['binding'], route=route, plan=plan, stage='deferred' if deferred else 'tutor',
                     minutes=None if deferred else minutes, started_at=None, waiting=[], active=[], active_unknown=False,
                     history=[], inbound={}, effect=None, interrupted=False, handoff=source,
                     session_id=str(uuid4()))
        return self._save(state, None)

    def timing(self, state, at):
        elapsed = interval(state['started_at'], at)
        waits = [interval(start, end) for start, end in state['waiting']]
        waiting = None if elapsed is None or None in waits else sum(waits)
        effect = state['effect']
        if effect and effect['status'] == 'waiting':
            waits.append(interval(effect['observed_at'], at))
            waiting = None if elapsed is None or None in waits else sum(waits)
        active = (sum(interval(*span) for span in state['active'])
                  if state['active'] and not state['active_unknown'] else None)
        require(elapsed is None or (active or 0) + (waiting or 0) <= elapsed, 'E_CLOCK_TOTAL')
        return dict(elapsed_seconds=elapsed, active_seconds=active, waiting_seconds=waiting)

    def _budget(self, state, at):
        if state['history']:
            interval(state['history'][-1]['completed_at'], at)
        elapsed = self.timing(state, at)['elapsed_seconds']
        require(elapsed is not None and elapsed < state['minutes'] * 60, 'E_CONVERSATION_TIME_LIMIT')

    def _prepare(self, route, receipt, scope, resource, effect):
        state = self.restore(route, receipt)
        require(not state['interrupted'] and state['effect'] is None, 'E_RECONCILE_FIRST')
        require(state['stage'] == effect['stage'], 'E_CONVERSATION_STAGE')
        if effect['kind'] == 'task':
            packet_digest = effect['packet']['input']['artifact_sha256']
            require(all(old['kind'] != 'task' or old['stage'] != state['stage'] or
                        old['packet']['input']['artifact_sha256'] != packet_digest
                        for old in state['history']), 'E_SEMANTIC_REPLAY')
        revision = self._authorize(state, scope, resource)
        at = self.clock()
        if state['started_at'] is not None or state['history']:
            self._budget(state, at)
        else:
            require(state['stage'] == 'tutor' and instant(at) is not None, 'E_CONVERSATION_TIME_LIMIT')
        state['effect'] = dict(effect, status='uncertain', prepared_at=at, scope=scope,
                               resource=resource, authority_revision=revision, checkpoint=receipt,
                               packet_sha256=digest(effect['packet']))
        return self._save(state, receipt)

    def prepare_task(self, route, receipt, stage, packet):
        """Reference a prepared packet kept in its authorized specialist workspace."""
        require(set(packet) == {'artifact_path', 'artifact_sha256'} and
                isinstance(packet['artifact_path'], str) and packet['artifact_path'] and
                isinstance(packet['artifact_sha256'], str) and
                len(packet['artifact_sha256']) == 64 and
                all(value in '0123456789abcdef' for value in packet['artifact_sha256']),
                'E_TASK_PACKET_REFERENCE')
        agent, scope = TASKS[stage]
        state = self.restore(route, receipt)
        request = dict(agent=agent, assignment=state['assignment'], binding=state['binding'],
                       input=packet, delegation_limit=0)
        return self._prepare(route, receipt, scope, state['plan'],
                             dict(kind='task', stage=stage, packet=request))

    def prepare_message(self, route, receipt, consumer):
        state = self.restore(route, receipt)
        stage = state['stage']
        require(stage in MESSAGES, 'E_CONVERSATION_STAGE')
        _, scope = MESSAGES[stage]
        handoff = state['handoff']
        self._authorize(state, scope, state['plan'])
        if stage in ('tutor-question', 'tutor-message'):
            require(consumer.execution['plan'] == state['plan'], 'E_CONVERSATION_PLAN')
            if state.get('tutor_output_prepared'):
                output = consumer.recover_output(handoff)
                kind = output['response']['turn']['kind']
                require(output['execution']['binding'] == state['binding'] and
                        output['conversation_session_id'] == state['session_id'] and
                        output['input_sha256'] == state['history'][-1]['packet']['input']['artifact_sha256'] and
                        (kind == 'participation_request') == (stage == 'tutor-question'),
                        'E_CONVERSATION_QUESTION')
                view = {'text': output['response']['turn']['text']}
            else:
                # Historical caller: the checkpoint must already have actual evidence.
                record = consumer.recover(handoff)
                expected = 'waiting-for-response' if stage == 'tutor-question' else 'active'
                require(record['status'] == expected and record['turns'][-1]['kind'] in (
                    'participation_request', 'explanation', 'worked_example', 'feedback', 'adaptation')
                    and record['execution']['binding'] == state['binding'], 'E_CONVERSATION_QUESTION')
                view = {'text': record['turns'][-1]['text']}
        else:
            frozen = prospective.verify(consumer)
            require(handoff == frozen and frozen['plan'] == state['plan'] and
                    frozen['binding'] == state['binding'], 'E_CONVERSATION_MEMBERSHIP')
            _, assessment, _ = consumer.recover()
            view = {key: assessment[key] for key in ('instructions', 'items')}
        return self._prepare(route, receipt, 'messaging', state['plan'],
                             dict(kind='message', stage=stage, packet=view, checkpoint_to_send=handoff,
                                  response_reference=str(uuid4()),
                                  **({'prepared_output': handoff} if state.get('tutor_output_prepared')
                                     and stage.startswith('tutor-') else {})))

    def dispatch(self, route, receipt, send):
        """Invoke a native callback once, with a durable claim before the effect."""
        state = self.restore(route, receipt)
        effect = state['effect']
        require(not state['interrupted'] and effect and effect['status'] == 'uncertain'
                and 'claimed_at' not in effect, 'E_RECONCILE_FIRST')
        if effect['kind'] == 'message':
            self._authorize(state, MESSAGES[state['stage']][1], state['plan'])
        self._authorize(state, effect['scope'], effect['resource'])
        at = self.clock()
        interval(effect['prepared_at'], at)
        if not state['history'] and state['stage'] == 'tutor':
            require(instant(at) is not None, 'E_CONVERSATION_TIME_LIMIT')
        else:
            self._budget(state, at)
        effect['claimed_at'] = at
        claimed = self._save(state, receipt)
        # An exception leaves the durable claim uncertain.
        self._authorize(state, effect['scope'], effect['resource'])
        if effect['kind'] == 'message':
            self._authorize(state, MESSAGES[state['stage']][1], state['plan'])
        if state['started_at'] is not None:
            self._budget(state, self.clock())
        return claimed, send(deepcopy(effect), deepcopy(route), claimed)

    def observe(self, route, receipt, status, native_id, at):
        """Record authenticated evidence for the prepared effect and native ID."""
        state = self.restore(route, receipt)
        effect = state['effect']
        require(status in ('queued', 'delivered') and isinstance(native_id, str) and native_id,
                'E_NATIVE_RECEIPT')
        evidence = dict(status=status, native_id=native_id, at=at)
        candidates = ([effect] if effect else []) + state['history'][-1:]
        if any(evidence in candidate.get('receipts', []) for candidate in candidates):
            return receipt
        if effect is None and state['history']:
            old = state['history'][-1]
            if (old.get('native_id') == native_id and old.get('observed_at') == at and
                    status == 'delivered' and old['kind'] == 'message'):
                return receipt
        if effect and effect.get('native_id') == native_id and effect.get('observed_at') == at and (
                effect['status'] == status or status == 'delivered' and effect['status'] == 'waiting'):
            return receipt
        require(effect and 'claimed_at' in effect and isinstance(native_id, str) and native_id and
                (effect['status'], status) in {('uncertain', 'queued'), ('uncertain', 'delivered'),
                                               ('queued', 'delivered')} and
                effect.get('native_id', native_id) == native_id, 'E_NATIVE_RECEIPT')
        interval(effect['claimed_at'], at)
        interval(effect.get('observed_at'), at)
        if effect['kind'] == 'message':
            require(all(old['kind'] != 'message' or old.get('native_id') != native_id
                        for old in state['history']), 'E_NATIVE_MESSAGE_REUSED')
        effect.setdefault('receipts', []).append(evidence)
        effect.update(status=status, native_id=native_id, observed_at=at)
        if status == 'delivered' and effect['kind'] == 'message':
            if 'prepared_output' in effect:
                measured = self.timing(state, at)
                effect['delivery_timing'] = {
                    key: int(value) if value is not None else None for key, value in measured.items()}
                effect['delivery_timing']['time_source'] = 'runtime delivery and local work observations'
                return self._save(state, receipt)
            if state['stage'] == 'tutor-message':
                return self._advance(state, receipt, 'tutor', state['handoff'])
            effect['status'] = 'waiting'
        return self._save(state, receipt)

    def finalize_tutor_delivery(self, route, receipt, consumer):
        """Reconcile actual delivery into A05, then release any buffered response."""
        state = self.restore(route, receipt)
        effect = state['effect']
        require(not state['interrupted'] and effect and 'prepared_output' in effect and
                effect['status'] in ('delivered', 'waiting'), 'E_TUTOR_DELIVERY')
        self._authorize(state, 'tutoring', state['plan'])
        self._authorize(state, 'messaging', state['plan'])
        self._budget(state, self.clock())
        require(consumer.execution['plan'] == state['plan'], 'E_CONVERSATION_PLAN')
        output = consumer.recover_output(effect['prepared_output'])
        require(output['execution']['binding'] == state['binding'] and
                output['conversation_session_id'] == state['session_id'], 'E_CONVERSATION_OWNER')
        checkpoint = consumer.finalize_output(effect['prepared_output'], effect['native_id'],
                                              effect['delivery_timing'])
        record = consumer.recover(checkpoint)
        require(record['previous'] == output['predecessor'] and
                record['turns'][-1]['event_id'] == effect['native_id'] and
                record['turns'][-1]['text'] == effect['packet']['text'], 'E_TUTOR_DELIVERY')
        effect['checkpoint_to_send'] = checkpoint
        effect['finalized_checkpoint'] = checkpoint
        if state['stage'] == 'tutor-message':
            return self._advance(state, receipt, 'tutor', checkpoint)
        require(record['status'] == 'waiting-for-response', 'E_TUTOR_DELIVERY')
        effect['status'] = 'waiting'
        pending = effect.get('early_response')
        if pending is not None and not (
                pending['reply_to'] == effect['native_id'] or
                pending.get('response_reference') == effect['response_reference']):
            # Keep unmatched ingress as evidence, without consuming the question.
            effect['unmatched_response'] = effect.pop('early_response')
            pending = None
        saved = self._save(state, receipt)
        if pending is not None:
            return self.inbound(route, saved, pending)
        return saved

    def on_message(self, connection, message, received_at):
        """Map one authenticated OpenBot InboundMessage into the waiting checkpoint."""
        quote = message.get('replyTo') or {}
        route = dict(connection=connection, channel=message['platformChannelId'],
                     thread=message['threadKey'], sender=message['authorId'])
        receipt, _ = self.latest(route)
        event = dict(message_id=message['platformMessageId'], reply_to=quote.get('messageId'),
                     received_at=received_at, text=message['text'])
        # A supported adapter may carry this correlation metadata separately
        # from user text. It never replaces the authenticated participant route.
        if isinstance(message.get('responseReference'), str):
            event['response_reference'] = message['responseReference']
        return self.inbound(route, receipt, event)

    def inbound(self, route, receipt, event):
        state = self.restore(route, receipt)
        fields = {'message_id', 'reply_to', 'received_at', 'text'}
        require(fields <= set(event) and set(event) - fields <= {'response_reference', 'provenance'} and
                all(isinstance(event[k], str) and event[k].strip() for k in
                    ('message_id', 'text')) and
                ('response_reference' not in event or
                 isinstance(event['response_reference'], str) and event['response_reference'].strip()) and
                (event['reply_to'] is None or isinstance(event['reply_to'], str)) and
                (event['received_at'] is None or isinstance(event['received_at'], str)), 'E_INBOUND_EVENT')
        if 'provenance' in event:
            source = event['provenance']
            require(set(source) == {'kind', 'source', 'operator_id', 'attested_at'} and
                    source['kind'] == 'operator-attested' and source['source'] == 'synthetic-lab' and
                    source['operator_id'] == self.principal and instant(source['attested_at']) is not None,
                    'E_SYNTHETIC_PROVENANCE')
        message_id = event['message_id']
        # Local receive timestamps can differ on replay. Preserve the first one.
        # Processing time is local telemetry and may differ on delivery replay.
        checksum = digest({key: value for key, value in event.items()
                           if key not in ('received_at', 'processing_observed_at')})
        if message_id in state['inbound']:
            require(state['inbound'][message_id] == checksum, 'E_INBOUND_CONFLICT')
            return receipt
        effect = state['effect']
        native_match = event['reply_to'] is not None and effect and effect.get('native_id') == event['reply_to']
        reference_match = ('response_reference' in event and effect and
                           event['response_reference'] == effect.get('response_reference'))
        unverified_quote = (effect and effect['status'] == 'uncertain' and
                            'native_id' not in effect and bool(event['reply_to']))
        if (not state['interrupted'] and effect and 'prepared_output' in effect and
                state['stage'] == 'tutor-question' and 'claimed_at' in effect and
                effect['status'] in ('uncertain', 'queued', 'delivered') and
                (native_match or reference_match or unverified_quote) and message_id != event['reply_to']):
            self._authorize(state, 'messaging', state['plan'])
            pending = effect.get('early_response')
            require(pending is None or digest({k: v for k, v in pending.items() if k != 'received_at'})
                    == checksum, 'E_INBOUND_CONFLICT')
            if pending is not None:
                return receipt
            effect['early_response'] = deepcopy(event)
            return self._save(state, receipt)
        require(not state['interrupted'] and effect and effect['status'] == 'waiting' and
                (native_match or reference_match) and message_id != event['reply_to'],
                'E_OUTSTANDING_QUESTION')
        pending = effect.get('early_response')
        require(pending is None or digest({k: v for k, v in pending.items() if k != 'received_at'})
                == checksum, 'E_INBOUND_CONFLICT')
        if pending is not None:
            event = deepcopy(pending)  # Keep the first authenticated receive observation.
        stage, scope = MESSAGES[state['stage']]
        self._authorize(state, scope, state['plan'])
        self._authorize(state, 'messaging', state['plan'])
        observed_at = self.clock()
        self._budget(state, observed_at)
        interval(effect['observed_at'], observed_at)
        if event['received_at'] is not None:
            interval(event['received_at'], observed_at)
        wait_start = effect['observed_at']
        if (wait_start is not None and event['received_at'] is not None and
                instant(event['received_at']) < instant(wait_start)):
            require('prepared_output' in effect, 'E_CLOCK_ORDER')
            wait_start = None  # Receipt observation is later than ingress; duration is unknown.
        state['waiting'].append([wait_start, event['received_at']])
        state['inbound'][message_id] = checksum
        response = dict(event, processing_observed_at=observed_at,
                        checkpoint=effect['checkpoint_to_send'], binding=state['binding'],
                        session_id=state['session_id'], event_id=message_id)
        return self._advance(state, receipt, stage, response)

    def inbound_attested(self, route, receipt, event, attested_at):
        """Accept a synthetic lab event explicitly attested by this trusted writer."""
        require(isinstance(attested_at, str) and instant(attested_at) is not None,
                'E_SYNTHETIC_PROVENANCE')
        require('provenance' not in event, 'E_SYNTHETIC_PROVENANCE')
        state = self.restore(route, receipt)
        identity, _ = self.registry()
        learner = authorization.one([row for row in identity['identity']['learners']
                                     if row['learner_id'] == state['binding']['learner_id']])
        require(identity['identity']['contract_version'] == '0.2.0' and
                learner.get('data_class') == 'synthetic', 'E_REAL_DATA_BLOCKED')
        synthetic = dict(event, provenance=dict(kind='operator-attested', source='synthetic-lab',
                                                operator_id=self.principal, attested_at=attested_at))
        return self.inbound(route, receipt, synthetic)

    def tutor_response(self, route, receipt, checkpoint):
        state = self.restore(route, receipt)
        self._authorize(state, 'tutoring', state['plan'])
        require(state['stage'] == 'tutor' and state['history'] and
                state['history'][-1]['stage'] == 'tutor-question', 'E_EXTERNAL_SUBMISSION')
        event = state['handoff']
        require(event['checkpoint'] == checkpoint, 'E_EXTERNAL_SUBMISSION')
        observed_at = self.clock()
        self._budget(state, observed_at)
        timing = self.timing(state, observed_at)
        return dict(event, timing={key: (int(value) if value is not None else None)
                                   for key, value in timing.items()} |
                    {'time_source': 'runtime receive and local processing observations'},
                    timing_sources={'runtime_received_at': event.get('received_at'),
                                    'locally_observed_at': observed_at})

    def _advance(self, state, receipt, stage, handoff):
        at = self.clock()
        interval(state['effect']['claimed_at'], at)
        state['history'].append(dict(state['effect'], completed_with=handoff, completed_at=at))
        state.update(stage=stage, handoff=handoff, effect=None)
        return self._save(state, receipt)

    def complete_task(self, route, receipt, recover):
        """Recover exact published output via the stage's read-only contract verifier."""
        state = self.restore(route, receipt)
        effect = state['effect']
        require(not state['interrupted'] and effect and effect['kind'] == 'task' and
                'claimed_at' in effect, 'E_TASK_RECOVERY')
        self._authorize(state, effect['scope'], state['plan'])
        result = recover(deepcopy(effect))
        stage = state['stage']
        require(result['binding'] == state['binding'], 'E_CONVERSATION_OWNER')
        require(result.get('packet_sha256') == effect['packet_sha256'] and
                result.get('checkpoint') == effect['checkpoint'] and
                result.get('task_id') == effect.get('native_id', result.get('task_id')),
                'E_TASK_CORRELATION')
        task_id = result.get('task_id')
        if task_id is not None:
            require(isinstance(task_id, str) and task_id, 'E_NATIVE_RECEIPT')
            effect['native_id'] = task_id
        handoff = result['handoff']
        if result.get('insufficient'):
            require(stage in ('tutor', 'generate', 'select') and
                    result['insufficient'] in ('sources', 'coverage'), 'E_CURRICULUM_ROUTE')
            next_stage = 'explore' if result['insufficient'] == 'sources' else 'curriculum'
        elif stage == 'tutor':
            state['tutor_output_prepared'] = result['status'] in ('prepared-question', 'prepared-message')
            state['active_unknown'] |= not effect.get('active_measured', False)
            next_stage = {'active': 'tutor', 'visible': 'tutor-message',
                          'waiting-for-response': 'tutor-question',
                          'prepared-question': 'tutor-question', 'prepared-message': 'tutor-message',
                          'completed': 'generate'}[result['status']]
        else:
            next_stage = NEXT[stage]
        return self._advance(state, receipt, next_stage, handoff)

    def tutoring_started(self, route, receipt, at):
        """Record the runtime's actual tutoring start, separately from enqueue."""
        state = self.restore(route, receipt)
        effect = state['effect']
        require(not state['history'] and state['stage'] == 'tutor' and effect and
                'claimed_at' in effect and state['started_at'] is None and
                interval(effect['claimed_at'], at) is not None and
                interval(at, self.clock()) is not None, 'E_TUTORING_START_TIME')
        self._authorize(state, 'tutoring', state['plan'])
        state['started_at'] = at
        return self._save(state, receipt)

    def measure_active(self, route, receipt, started_at, ended_at):
        """Record an authenticated actual tutoring work interval for the outstanding task."""
        state = self.restore(route, receipt)
        effect = state['effect']
        require(effect and effect['kind'] == 'task' and state['stage'] == 'tutor'
                and 'claimed_at' in effect and None not in (started_at, ended_at),
                'E_ACTIVE_INTERVAL')
        self._authorize(state, 'tutoring', state['plan'])
        interval(effect['claimed_at'], started_at)
        require(interval(state['started_at'], started_at) is not None, 'E_ACTIVE_INTERVAL')
        if state['active']:
            interval(state['active'][-1][1], started_at)
        interval(started_at, ended_at)
        require(interval(ended_at, self.clock()) is not None, 'E_ACTIVE_INTERVAL')
        state['active'].append([started_at, ended_at])
        effect['active_measured'] = True
        return self._save(state, receipt)

    def interrupt(self, route, receipt, reason):
        state = self.restore(route, receipt)
        require(not state['interrupted'], 'E_INTERRUPTED')
        at = self.clock()
        instant(at)
        state['interrupted'] = dict(reason=reason, at=at)
        state.setdefault('interruptions', []).append(state['interrupted'])
        return self._save(state, receipt)

    def resume(self, route, receipt):
        state = self.restore(route, receipt)
        require(state['interrupted'], 'E_NOT_INTERRUPTED')
        require(not self._has_active_session(state['binding']['learner_id'], state['assignment']),
                'E_LEARNER_SESSION_ACTIVE')
        at = self.clock()
        if state['started_at'] is not None or state['history']:
            self._budget(state, at)
        interval(state['interrupted']['at'], at)
        state['interruptions'].append(dict(resumed_at=at))
        state['interrupted'] = False
        return self._save(state, receipt)
