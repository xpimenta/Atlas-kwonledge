"""A00 ingress, authorization, delivery and checkpoint regressions."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest

from contracts.extraction.contract import Rejected
from contracts.orchestration.conversation import Conversation


class PlanDelivery:
    def __init__(self, binding, decision='adjust', intervention=True):
        self.source = {'binding': binding}
        self.record = dict(adaptation=dict(decision=decision, intervention={'minutes': 1}
                                           if intervention else None), authority={'minutes': 2})

    def load(self, reference):
        return self.source, self.record, {}


class ConversationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.at = datetime(2026, 12, 6, tzinfo=timezone.utc)
        self.a00 = self.reopen()
        self.route = dict(connection='wa-lab', channel='chat', thread='dm', sender='fixture')
        self.binding = dict(contract_version='0.1.0', learner_id='learner', goal_id='goal')
        self.owner = dict(binding=self.binding, assignment='A122', participant='participant')
        self.participant = dict(self.route, **self.owner, state='active')
        self.plan = dict(artifact_path='plan.json', artifact_sha256='0' * 64)
        self.identity = dict(contract_version='0.2.0', revision=1,
                             learners=[dict(learner_id='learner', state='active', data_class='synthetic')],
                             goals=[dict(learner_id='learner', goal_id='goal', title='Synthetic goal', state='active')],
                             grants=[dict(learner_id='learner', goal_id='goal', principal_id='operator',
                                          state='active', operations=['context.read', 'artifact.persist',
                                                                     'learner.process'])])
        self.grants = [dict(self.owner, scope=scope, state='active', resource=self.plan)
                       for scope in ('tutoring', 'assessment', 'messaging', 'curriculum')]
        self.registry = self.revise()

    def reopen(self):
        return Conversation(self.root, 'operator', lambda: self.at.isoformat() if self.at else None)

    def revise(self, participants=None, grants=None, identity=None):
        return self.a00.revise_registry(self.a00.registry()[1], self.identity if identity is None else identity,
                                        [self.participant] if participants is None else participants,
                                        self.grants if grants is None else grants)

    def start(self, **kwargs):
        return self.a00.start(self.route, PlanDelivery(self.binding, **kwargs), self.plan, 2)

    def multi_registry(self):
        identity = deepcopy(self.identity)
        identity.update(contract_version='0.2.0', revision=identity['revision'] + 1)
        identity['learners'].append(dict(learner_id='learner-b', state='active', data_class='synthetic'))
        goals = [('goal-two', 'learner'), ('goal-b-one', 'learner-b'), ('goal-b-two', 'learner-b')]
        for goal_id, learner_id in goals:
            identity['goals'].append(dict(goal_id=goal_id, learner_id=learner_id,
                                          state='active', title='Synthetic '+goal_id))
            identity['grants'].append(dict(learner_id=learner_id, goal_id=goal_id,
                principal_id='operator', state='active', operations=['context.read',
                'artifact.persist', 'learner.process']))
        route_peer = dict(connection='wa-lab', channel='chat', thread='other', sender='fixture-peer')
        peer_binding = dict(contract_version='0.1.0', learner_id='learner', goal_id='goal-two')
        peer = dict(route_peer, participant='participant-peer', binding=peer_binding,
                    assignment='peer-assignment', state='active')
        route_b = dict(connection='wa-lab', channel='chat', thread='dm-b', sender='fixture-b')
        binding_b = dict(contract_version='0.1.0', learner_id='learner-b', goal_id='goal-b-one')
        learner_b = dict(route_b, participant='participant-b', binding=binding_b,
                          assignment='learner-b-assignment', state='active')
        plan_peer = dict(artifact_path='goal-two.json', artifact_sha256='2'*64)
        plan_b = dict(artifact_path='learner-b.json', artifact_sha256='3'*64)
        rows = [self.participant, peer, learner_b]
        grants = deepcopy(self.grants)
        for row, plan in ((peer, plan_peer), (learner_b, plan_b)):
            grants.extend(dict(assignment=row['assignment'], participant=row['participant'],
                               binding=row['binding'], scope=scope, state='active', resource=plan)
                           for scope in ('tutoring', 'assessment', 'messaging', 'curriculum'))
        grants.extend(dict(assignment='switched-assignment', participant='participant',
                           binding=dict(contract_version='0.1.0', learner_id='learner', goal_id='goal-two'),
                           scope=scope, state='active', resource=plan_peer)
                       for scope in ('tutoring', 'assessment', 'messaging', 'curriculum'))
        _, receipt = self.a00.registry()
        self.a00.revise_registry(receipt, identity, rows, grants)
        return route_peer, peer_binding, peer, plan_peer, route_b, binding_b, learner_b, plan_b

    def waiting(self, route, receipt, state=None):
        state = self.a00.restore(route, receipt) if state is None else state
        state.update(stage='tutor-question', started_at=self.at.isoformat())
        state['effect'] = dict(kind='message', stage='tutor-question', status='waiting',
                               scope='messaging', resource=state.get('plan', self.plan),
                               claimed_at=self.at.isoformat(), observed_at=self.at.isoformat(),
                               native_id='native-question', response_reference='attested-ref',
                               checkpoint_to_send={'checkpoint': 'cp'})
        return self.a00._save(state, receipt)

    def prepare(self):
        return self.a00.prepare_task(self.route, self.start(), 'tutor', self.plan)

    def dispatch(self, receipt):
        return self.a00.dispatch(self.route, receipt, lambda *_: 'native-task')[0]

    def verified(self, handoff, **result):
        return lambda effect: dict(result, binding=self.binding, handoff=handoff,
                                   packet_sha256=effect['packet_sha256'],
                                   checkpoint=effect['checkpoint'], task_id=effect.get('native_id'))

    def test_participant_unknown_ambiguous_revoked(self):
        for rows, error in [([], 'UNRESOLVED'), ([self.participant] * 2, 'AMBIGUOUS'),
                            ([dict(self.participant, state='revoked')], 'INACTIVE')]:
            self.revise(rows)
            with self.assertRaisesRegex(Rejected, error):
                self.a00.resolve(self.route)

    def test_multiple_learners_goals_and_one_active_session_per_learner(self):
        route_peer, peer_binding, peer, peer_plan, route_b, binding_b, learner_b, plan_b = self.multi_registry()
        first = self.start()
        with self.assertRaisesRegex(Rejected, 'LEARNER_SESSION_ACTIVE'):
            self.a00.start(route_peer, PlanDelivery(peer_binding), peer_plan, 2)
        independent = self.a00.start(route_b, PlanDelivery(binding_b), plan_b, 2)
        first_state = self.a00.restore(self.route, first)
        second_state = self.a00.restore(route_b, independent)
        self.assertEqual('learner', first_state['binding']['learner_id'])
        self.assertEqual('learner-b', second_state['binding']['learner_id'])
        self.assertNotEqual(first_state['session_id'], second_state['session_id'])
        with self.assertRaises(Rejected):
            self.a00.restore(route_b, first)
        with self.assertRaises(Rejected):
            self.a00.restore(self.route, independent)
        with self.assertRaisesRegex(Rejected, 'GOAL_OWNER'):
            self.a00.select_goal(self.route, 'goal-b-one', 'learner-b-assignment')
        self.assertEqual({'goal', 'goal-two'},
                         {g['goal_id'] for g in self.a00.list_goals(self.route)})
        self.assertEqual({'goal-b-one', 'goal-b-two'},
                         {g['goal_id'] for g in self.a00.list_goals(route_b)})

    def test_goal_switch_checkpoints_pending_state_and_can_resume(self):
        route_peer, peer_binding, peer, peer_plan, *_ = self.multi_registry()
        receipt = self.waiting(self.route, self.start())
        switched = self.a00.select_goal(self.route, 'goal-two', 'switched-assignment')
        self.assertEqual(receipt['revision'] + 1, switched['suspended_checkpoint']['revision'])
        old = self.a00.restore_goal(self.route, 'goal', switched['suspended_checkpoint'])
        self.assertTrue(old['interrupted'])
        self.assertEqual('waiting', old['effect']['status'])
        registry, _ = self.a00.registry()
        selected = next(p for p in registry['participants'] if p['sender'] == self.route['sender'])
        self.assertEqual('goal-two', selected['binding']['goal_id'])
        # A concurrent route for this learner cannot start while the selected
        # goal session is active.
        goal_two = PlanDelivery(peer_binding)
        started = self.a00.start(self.route, goal_two, peer_plan, 2)
        with self.assertRaisesRegex(Rejected, 'LEARNER_SESSION_ACTIVE'):
            self.a00.start(route_peer, goal_two, peer_plan, 2)
        self.a00.select_goal(self.route, 'goal', 'A122')
        resumed, _ = self.a00.latest(self.route)
        continued = self.a00.resume(self.route, resumed)
        state = self.a00.restore(self.route, continued)
        self.assertFalse(state['interrupted'])
        self.assertEqual('waiting', state['effect']['status'])
        self.assertEqual(old['session_id'], state['session_id'])

    def test_goal_lifecycle_completion_and_creation(self):
        self.multi_registry()
        self.a00.complete_goal(self.route, 'goal')
        created = self.a00.create_goal(self.route, 'goal-three', 'Synthetic new goal')
        registry, _ = self.a00.registry()
        identity = deepcopy(registry['identity'])
        identity['revision'] += 1
        identity['grants'].append(dict(learner_id='learner', goal_id='goal-three',
            principal_id='operator', state='active', operations=['context.read',
            'artifact.persist', 'learner.process']))
        participants = registry['participants']
        grants = registry['grants']
        self.a00.revise_registry(created, identity, participants, grants)
        self.assertEqual('completed', next(g for g in self.a00.list_goals(self.route)
                                           if g['goal_id'] == 'goal')['state'])
        self.a00.suspend_goal(self.route, 'goal-three')
        self.a00.resume_goal(self.route, 'goal-three')
        self.assertEqual('active', next(g for g in self.a00.list_goals(self.route)
                                        if g['goal_id'] == 'goal-three')['state'])

    def test_goal_assignments_cannot_share_checkpoint_namespace(self):
        self.multi_registry()
        registry, receipt = self.a00.registry()
        participants = deepcopy(registry['participants'])
        primary = next(p for p in participants if p['sender'] == self.route['sender'])
        primary['goal_assignments'] = {
            'goal': dict(assignment='A122', binding=self.binding),
            'goal-two': dict(assignment='A122', binding=dict(
                contract_version='0.1.0', learner_id='learner', goal_id='goal-two'))}
        with self.assertRaisesRegex(Rejected, 'ASSIGNMENT_REUSED'):
            self.a00.revise_registry(receipt, registry['identity'], participants, registry['grants'])

    def test_suspend_and_resume_goal_preserves_its_active_session(self):
        receipt = self.start()
        with self.assertRaisesRegex(Rejected, 'GOAL_SESSION_ACTIVE'):
            self.a00.complete_goal(self.route, 'goal')
        self.a00.suspend_goal(self.route, 'goal')
        checkpoint, _ = self.a00._latest(self.a00._prefix('A122'))
        self.assertTrue(checkpoint['interrupted'])
        checkpoint_receipt = self.a00._latest(self.a00._prefix('A122'))[1]
        with self.assertRaisesRegex(Rejected, 'GOAL_INACTIVE'):
            self.a00.restore_goal(self.route, 'goal', checkpoint_receipt)
        self.a00.resume_goal(self.route, 'goal')
        latest, _ = self.a00.latest(self.route)
        continued = self.a00.resume(self.route, latest)
        self.assertEqual(self.a00.restore(self.route, continued)['session_id'],
                         self.a00.restore_goal(self.route, 'goal', continued)['session_id'])

    def test_operator_attested_synthetic_event_keeps_provenance(self):
        self.multi_registry()
        receipt = self.waiting(self.route, self.start())
        event = dict(message_id='synthetic-inbound', reply_to=None,
                     response_reference='attested-ref', received_at=None,
                     text='operator supplied synthetic response')
        accepted = self.a00.inbound_attested(self.route, receipt, event, self.at.isoformat())
        handoff = self.a00.restore(self.route, accepted)['handoff']
        self.assertEqual('operator-attested', handoff['provenance']['kind'])
        self.assertEqual('synthetic-lab', handoff['provenance']['source'])
        self.assertIsNone(handoff['received_at'])
        self.assertIsNotNone(handoff['processing_observed_at'])
        with self.assertRaisesRegex(Rejected, 'SYNTHETIC_PROVENANCE'):
            self.a00.inbound_attested(self.route, accepted, dict(event, message_id='forged'), None)

    def test_operator_attestation_cannot_enable_unclassified_learner_data(self):
        identity = deepcopy(self.identity)
        identity['learners'][0].pop('data_class')
        self.revise(identity=identity)
        with self.assertRaisesRegex(Rejected, 'REAL_DATA_BLOCKED'):
            self.a00.resolve(self.route)

    def test_revocation_and_registry_revision_before_dispatch(self):
        prepared = self.prepare()
        changed = deepcopy(self.grants)
        changed[0]['state'] = 'revoked'
        revised = self.revise(grants=changed)
        self.assertEqual(self.registry['revision'] + 1, revised['revision'])
        with self.assertRaisesRegex(Rejected, 'STALE_REGISTRY'):
            self.a00.revise_registry(self.registry, self.identity, [self.participant], self.grants)
        with self.assertRaisesRegex(Rejected, 'INACTIVE'):
            self.dispatch(prepared)
        self.assertEqual(prepared, self.reopen().latest(self.route)[0])

    def test_unknown_clock_and_elapsed_limit(self):
        prepared = self.prepare()
        current = self.at
        self.at = None
        with self.assertRaisesRegex(Rejected, 'TIME_LIMIT'):
            self.dispatch(prepared)
        self.at = current
        claimed = self.dispatch(prepared)
        self.assertIsNone(self.a00.timing(self.a00.restore(self.route, claimed),
                                          self.at.isoformat())['elapsed_seconds'])
        claimed = self.a00.tutoring_started(self.route, claimed, self.at.isoformat())
        self.at += timedelta(seconds=120)
        cut = self.a00.interrupt(self.route, claimed, 'clock expired')
        self.assertIsNone(self.a00.timing(self.a00.restore(self.route, cut), None)['elapsed_seconds'])
        with self.assertRaisesRegex(Rejected, 'TIME_LIMIT'):
            self.a00.resume(self.route, cut)

    def test_single_use_reference_dedup_conflict_unknown_time_and_recovery(self):
        receipt = self.start()
        state = self.a00.restore(self.route, receipt)
        state.update(stage='tutor-question', started_at=self.at.isoformat())
        state['effect'] = dict(kind='message', stage='tutor-question', status='waiting',
                               scope='messaging', resource=self.plan, claimed_at=self.at.isoformat(),
                               observed_at=self.at.isoformat(), native_id='native-question',
                               response_reference='one-use-ref',
                               checkpoint_to_send={'checkpoint': 'cp'})
        receipt = self.a00._save(state, receipt)
        event = dict(message_id='response-1', reply_to=None, response_reference='one-use-ref',
                     received_at=None, text='synthetic response')
        consumed = self.a00.inbound(self.route, receipt, event)
        recovered = self.reopen().restore(self.route, consumed)
        self.assertIsNone(recovered['handoff']['received_at'])
        self.assertIsNotNone(recovered['handoff']['processing_observed_at'])
        self.assertEqual(consumed, self.a00.inbound(self.route, consumed, event))
        with self.assertRaisesRegex(Rejected, 'INBOUND_CONFLICT'):
            self.a00.inbound(self.route, consumed, dict(event, text='conflicting replay'))
        with self.assertRaisesRegex(Rejected, 'OUTSTANDING_QUESTION'):
            self.a00.inbound(self.route, consumed, dict(event, message_id='response-2'))

    def test_native_quoted_message_correlation_remains_supported(self):
        receipt = self.start()
        state = self.a00.restore(self.route, receipt)
        state.update(stage='tutor-question', started_at=self.at.isoformat())
        state['effect'] = dict(kind='message', stage='tutor-question', status='waiting',
                               scope='messaging', resource=self.plan, claimed_at=self.at.isoformat(),
                               observed_at=self.at.isoformat(), native_id='native-question',
                               response_reference='one-use-ref',
                               checkpoint_to_send={'checkpoint': 'cp'})
        receipt = self.a00._save(state, receipt)
        response = dict(message_id='response-quoted', reply_to='native-question',
                        received_at=self.at.isoformat(), text='quoted response')
        advanced = self.a00.inbound(self.route, receipt, response)
        self.assertEqual('tutor', self.a00.restore(self.route, advanced)['stage'])

    def test_on_message_accepts_sideband_response_reference(self):
        receipt = self.waiting(self.route, self.start())
        message = dict(platformChannelId=self.route['channel'], threadKey=self.route['thread'],
                       authorId=self.route['sender'], platformMessageId='sideband-response',
                       responseReference='attested-ref', text='synthetic response')
        advanced = self.a00.on_message(self.route['connection'], message, None)
        state = self.a00.restore(self.route, advanced)
        self.assertEqual('tutor', state['stage'])
        self.assertIsNone(state['handoff']['received_at'])

    def test_unconfirmed_claim_recovers_without_resend(self):
        prepared = self.prepare()

        def crash(*_):
            raise OSError('native result unknown')

        with self.assertRaises(OSError):
            self.a00.dispatch(self.route, prepared, crash)
        fresh = self.reopen()
        claimed, state = fresh.latest(self.route)
        self.assertEqual('uncertain', state['effect']['status'])
        with self.assertRaisesRegex(Rejected, 'STALE_CHECKPOINT'):
            self.dispatch(prepared)
        with self.assertRaisesRegex(Rejected, 'RECONCILE_FIRST'):
            self.dispatch(claimed)
        queued = fresh.observe(self.route, claimed, 'queued', 'task1', self.at.isoformat())
        queued = fresh.tutoring_started(self.route, queued, self.at.isoformat())
        paused = fresh.interrupt(self.route, queued, 'restart')
        continued = fresh.resume(self.route, paused)
        self.assertEqual('queued', fresh.restore(self.route, continued)['effect']['status'])
        with self.assertRaisesRegex(Rejected, 'TASK_CORRELATION'):
            fresh.complete_task(self.route, continued, lambda _: dict(binding=self.binding))
        completed = fresh.complete_task(self.route, continued,
            self.verified({'report': 'durable'}, status='completed'))
        self.assertEqual('generate', fresh.restore(self.route, completed)['stage'])

    def test_defer_has_no_effect(self):
        receipt = self.start(decision='defer', intervention=False)
        self.assertEqual('deferred', self.a00.restore(self.route, receipt)['stage'])
        with self.assertRaisesRegex(Rejected, 'CONVERSATION_STAGE'):
            self.a00.prepare_task(self.route, receipt, 'tutor', self.plan)

    def test_curriculum_stops_after_one_pass(self):
        receipt = self.dispatch(self.prepare())
        receipt = self.a00.tutoring_started(self.route, receipt, self.at.isoformat())
        receipt = self.a00.complete_task(self.route, receipt,
            self.verified({'gap': 'fixture'}, insufficient='sources'))
        for stage, expected in [('explore', 'curriculum'), ('curriculum', 'blocked')]:
            receipt = self.dispatch(self.a00.prepare_task(self.route, receipt, stage, self.plan))
            receipt = self.a00.complete_task(self.route, receipt,
                self.verified({'publication': stage}))
            self.assertEqual(expected, self.a00.restore(self.route, receipt)['stage'])
