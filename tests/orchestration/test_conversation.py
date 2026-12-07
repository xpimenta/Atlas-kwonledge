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
        self.identity = dict(contract_version='0.1.0', revision=1, learners=[dict(learner_id='learner', state='active')],
                             goals=[dict(learner_id='learner', goal_id='goal', title='Synthetic goal', state='active')],
                             grants=[dict(learner_id='learner', goal_id='goal', principal_id='operator',
                                          state='active', operations=['context.read', 'artifact.persist',
                                                                     'learner.process'])])
        self.grants = [dict(self.owner, scope=scope, state='active', resource=self.plan)
                       for scope in ('tutoring', 'assessment', 'messaging', 'curriculum')]
        self.registry = self.revise()

    def reopen(self):
        return Conversation(self.root, 'operator', lambda: self.at.isoformat() if self.at else None)

    def revise(self, participants=None, grants=None):
        return self.a00.revise_registry(self.a00.registry()[1], self.identity,
                                        [self.participant] if participants is None else participants,
                                        self.grants if grants is None else grants)

    def start(self, **kwargs):
        return self.a00.start(self.route, PlanDelivery(self.binding, **kwargs), self.plan, 2)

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
