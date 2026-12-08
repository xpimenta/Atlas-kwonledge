"""Complete offline cycle using separate custody roots and external input doubles."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'learning_plan'))
import test_continuous as fixture
from contracts.assessment import custody, diagnostic, prospective, semantic_packets
from contracts.curriculum import publication
from contracts.extraction.contract import Rejected, encode, sha
from contracts.learning_plan import continuous, execution_custody
from contracts.tutoring import continuous as tutor
from contracts.review import knowledge
from contracts.research.persistence import publish_bytes
from contracts.orchestration.conversation import Conversation
from contracts.orchestration.coordinator import missing


class NativeBoundary:
    """Synthetic native adapter with an externally driven clock and ingress."""

    def __init__(self, root, registry, session, plan):
        registry = deepcopy(registry)
        registry.update(contract_version='0.2.0', revision=registry['revision'] + 1)
        for learner in registry['learners']:
            learner['data_class'] = 'synthetic'
        self.at = datetime(2026, 12, 6, tzinfo=timezone.utc)
        self.a00 = Conversation(root, 'a05-tutor', self.now)
        self.route = dict(connection='synthetic-wa', channel='chat', thread='dm', sender='fixture')
        self.owner = dict(binding=plan['binding'], assignment='A122-cycle', participant='participant')
        participant = dict(self.route, **self.owner, state='active')
        grants = [dict(self.owner, scope=scope, state='active', resource=plan['plan'])
                  for scope in ('tutoring', 'assessment', 'messaging', 'analysis', 'strategy')]
        self.a00.revise_registry(None, registry, [participant], grants)
        self.receipt = self.a00.start(self.route, session.delivery, plan['plan'], 2)

    def now(self):
        return self.at.isoformat()

    def tick(self, seconds=1):
        self.at += timedelta(seconds=seconds)

    def observe(self, status, native_id):
        self.receipt = self.a00.observe(self.route, self.receipt, status, native_id, self.now())

    def dispatch(self, prepared):
        sent = []
        self.receipt, _ = self.a00.dispatch(self.route, prepared, lambda effect, *_: sent.append(effect))
        return sent[0]

    def task(self, stage, packet, specialist_root):
        data = encode(packet)
        checksum = sha(data)
        path = 'artifacts/a122-native-packets/' + checksum + '.json'
        publish_bytes(specialist_root, path, data)
        locator = dict(artifact_path=path, artifact_sha256=checksum)
        effect = self.dispatch(self.a00.prepare_task(self.route, self.receipt, stage, locator))
        self.observe('queued', 'task-' + str(self.receipt['revision']))
        return effect

    def complete(self, handoff, **result):
        self.receipt = self.a00.complete_task(self.route, self.receipt, lambda effect: dict(
            result, binding=self.owner['binding'], handoff=handoff,
            packet_sha256=effect['packet_sha256'], checkpoint=effect['checkpoint'],
            task_id=effect.get('native_id')))

    def message(self, consumer, native_id, lose_ack=False):
        prepared = self.a00.prepare_message(self.route, self.receipt, consumer)
        if lose_ack:
            def unconfirmed(*_):
                raise OSError('synthetic send lost its acknowledgement')

            try:
                self.a00.dispatch(self.route, prepared, unconfirmed)
            except OSError:
                self.receipt, state = self.a00.latest(self.route)
                effect = state['effect']
                try:
                    self.dispatch(self.receipt)
                except Rejected as error:
                    if str(error) != 'E_RECONCILE_FIRST':
                        raise
                else:
                    raise AssertionError('The uncertain message was dispatched twice')
            else:
                raise AssertionError('The missing acknowledgement was ignored')
        else:
            effect = self.dispatch(prepared)
        self.observe('delivered', native_id)
        if 'prepared_output' in effect:
            self.a00 = Conversation(self.a00.root, 'a05-tutor', self.now)
            self.receipt = self.a00.finalize_tutor_delivery(self.route, self.receipt, consumer)
        return effect

    def inbound(self, event):
        self.receipt = self.a00.inbound(self.route, self.receipt, event)
        return self.a00.restore(self.route, self.receipt)['handoff']

    def external(self, message_id, reply_to, text):
        return dict(message_id=message_id, reply_to=reply_to, received_at=self.now(), text=text)



class ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.ContinuousTests.setUpClass()
        cls.addClassCleanup(fixture.ContinuousTests.doClassCleanups)

    def setUp(self):
        self.f = fixture.ContinuousTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        for principal in ('a05-tutor', 'a06-assessor'):
            grant = deepcopy(self.f.registry['grants'][0])
            self.f.registry['grants'].append(dict(grant, principal_id=principal))
        self.f.c.authority.update(intervention_allowed=True, minutes=5)

    def plan(self, decision, intervention):
        packet = self.f.c.complete()
        response = self.f.response(packet, decision)
        if intervention:
            priority = response['adaptation']['priorities'][0]
            response['adaptation']['intervention'] = dict(minutes=2, activities=[
                dict(objective_id=priority['objective_id'], instruction='Synthetic retrieval',
                     minutes=2, knowledge=priority['knowledge'])])
        return self.f.c.complete(response)

    def transfer(self, root, target, reference):
        receipt = json.loads(publication.read_published(root, reference['artifact_path']))
        for ref in [reference] + receipt['documents']:
            publication.persist(target, ref['artifact_path'], publication.read_published(root, ref['artifact_path']))
        return {**{k: receipt[k] for k in ('binding', 'issuer_principal', 'recipient_principal',
                                           'source_root_id', 'target_root_id')}, 'receipt': reference}

    def root(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        return Path(temp.name).resolve()

    def receive(self, handoff, principal):
        root = self.root()
        ref = execution_custody.issue(self.f.c, handoff, principal, principal + '-root')
        delivery = self.transfer(self.f.root, root, ref)
        return execution_custody.Received(root, lambda: self.f.registry, principal,
                                          principal + '-root', lambda: delivery)

    def session(self, plan, slot):
        delivery = self.receive(plan, 'a05-tutor')
        execution = dict(authorization_id='operator-session', execute=True, minutes=2,
                         binding=plan['binding'], plan=plan['plan'], session_id='session-120')
        slot['execution'] = deepcopy(execution)
        return tutor.Session(delivery, execution, lambda: slot.get('execution'), lambda _: slot.get('event'))

    def timing(self, elapsed, active, wait):
        return dict(elapsed_seconds=elapsed, active_seconds=active, waiting_seconds=wait,
                    time_source='external synthetic clock')

    def test_interactive_wait_interruption_and_recovery(self):
        plan = self.plan('adjust', True)
        slot = {}
        s = self.session(plan, slot)
        start = s.start()
        p = s.prepare(start)
        knowledge = p['packet']['activities'][0]['knowledge']
        response = dict(packet_sha256=p['packet_sha256'], turn=dict(activity=0,
                        kind='participation_request', text='Recall the concept.', knowledge=knowledge,
                        observations=[]))
        with self.assertRaises(Rejected):
            s.tutor_turn(start, {**response, 'packet_sha256': 'stale'}, self.timing(2, 2, 0), 'prompt')
        waiting = s.tutor_turn(start, response, self.timing(2, 2, 0), 'prompt')
        fresh = tutor.Session(s.delivery, s.execution, s.current_execution, s.external_response)
        self.assertEqual('waiting-for-response', fresh.prepare(waiting)['status'])
        restart = dict(registry=self.f.registry, execution=s.execution,
                       delivery=s.delivery.trusted_delivery(), checkpoint=waiting)
        (s.delivery.root / 'restart.json').write_bytes(encode(restart))
        program = '''
import json, sys
from pathlib import Path
from contracts.learning_plan.execution_custody import Received
from contracts.tutoring.continuous import Session
root = Path(sys.argv[1])
state = json.loads((root / 'restart.json').read_bytes())
delivery = state['delivery']
received = Received(root, lambda: state['registry'], delivery['recipient_principal'],
                    delivery['target_root_id'], lambda: delivery)
session = Session(received, state['execution'], lambda: state['execution'], None)
print(session.recover(state['checkpoint'])['status'])
'''
        process = subprocess.run([sys.executable, '-B', '-c', program, str(s.delivery.root)],
                                 capture_output=True, text=True, timeout=60, check=True)
        self.assertEqual('waiting-for-response', process.stdout.strip())
        paused = s.interrupt(waiting, 'Connection interrupted', self.timing(3, 2, 1), 'pause')
        waiting = fresh.resume(paused, 'Connection restored', self.timing(4, 2, 2), 'reconnect')
        self.assertEqual('waiting-for-response', fresh.prepare(waiting)['status'])
        with self.assertRaisesRegex(Rejected, 'E_EXTERNAL_SUBMISSION'):
            fresh.learner_turn(waiting)
        slot['event'] = dict(checkpoint=waiting, binding=plan['binding'], text='Fixture participant reply',
                             timing=self.timing(10, None, None), event_id='external-1')
        resumed = fresh.learner_turn(waiting)
        self.assertEqual('active', s.recover(resumed)['status'])
        self.assertIsNone(s.recover(resumed)['turns'][-1]['active_seconds'])
        self.assertIsNone(s.recover(resumed)['turns'][-1]['waiting_seconds'])
        before = self.f.root / plan['plan']['artifact_path']
        original = before.read_bytes()
        stopped = fresh.interrupt(resumed, 'Operator interrupted', self.timing(None, None, None), 'stop')
        report = fresh.report(stopped)
        evidence = json.loads(publication.read_published(s.delivery.root, report['report']['artifact_path']))
        self.assertEqual('interrupted', report['status'])
        self.assertEqual(plan['plan'], evidence['plan'])
        self.assertEqual(1, len(evidence['exposure']))
        self.assertEqual(1, len(evidence['remaining_activities']))
        self.assertIsNone(evidence['time']['elapsed_seconds'])
        self.assertIsNone(evidence['time']['active_seconds'])
        self.assertIsNone(evidence['time']['waiting_seconds'])
        self.assertIsNone(evidence['time']['unclassified_seconds'])
        self.assertEqual(original, before.read_bytes())
        continued = fresh.resume(stopped, 'Authorized resumption', self.timing(15, 2, 8), 'resume')
        self.assertEqual('active', fresh.recover(continued)['status'])
        self.assertEqual(report, fresh.report(stopped))
        slot.pop('execution')
        with self.assertRaisesRegex(Rejected, 'REVOKED'):
            fresh.recover(stopped)

    def complete_tutoring(self, plan, slot, s, native):
        ref = s.start()
        for kind in ('participation_request', 'feedback', 'activity_completed', 'completion'):
            if kind != 'participation_request':
                native.tick()
            prepared = s.prepare(ref)
            effect = native.task('tutor', prepared, s.delivery.root)
            if kind == 'participation_request':
                native.receipt = native.a00.tutoring_started(native.route, native.receipt, native.now())
            if kind in ('participation_request', 'feedback'):
                native.tick(2)
            native.receipt = native.a00.measure_active(native.route, native.receipt,
                                                      effect['claimed_at'], native.now())
            state = native.a00.restore(native.route, native.receipt)
            measured = native.a00.timing(state, native.now())
            timing = self.timing(*(int(measured[key]) for key in tutor.TIMES))
            content = dict(activity=0, kind=kind, text='Fixture ' + kind,
                           knowledge=prepared['packet']['activities'][0]['knowledge'], observations=[])
            response = dict(packet_sha256=prepared['packet_sha256'], turn=content)
            if kind in tutor.EXPOSURE:
                before = ref
                state = native.a00.restore(native.route, native.receipt)
                output = s.prepare_output(ref, response, timing, state['session_id'])
                self.assertEqual(before, ref)
                self.assertFalse(any(t['text'] == content['text'] for t in s.recover(ref)['turns']))
                s = tutor.Session(s.delivery, s.execution, s.current_execution, s.external_response)
                self.assertEqual(response, s.recover_output(output)['response'])
            else:
                ref = s.tutor_turn(ref, response, timing, kind)
            if kind == 'completion':
                native.complete(s.report(ref), status='completed')
            elif kind == 'participation_request':
                native.complete(output, status='prepared-question')
                native.message(s, 'prompt-1', lose_ack=True)
                ref = native.a00.restore(native.route, native.receipt)['effect']['finalized_checkpoint']
                with self.assertRaisesRegex(Rejected, 'RECONCILE_FIRST'):
                    native.a00.prepare_task(native.route, native.receipt, 'tutor', effect['packet']['input'])
                with self.assertRaisesRegex(Rejected, 'EXTERNAL_SUBMISSION'):
                    s.learner_turn(ref)
                native.tick(5)
                event = native.external('external-1', 'prompt-1', 'External submitted reply')
                with self.assertRaisesRegex(Rejected, 'OUTSTANDING_QUESTION'):
                    native.inbound(dict(event, reply_to='unrelated'))
                native.a00 = Conversation(native.a00.root, 'a05-tutor', native.now)
                self.assertEqual(native.receipt, native.a00.latest(native.route)[0])
                native.receipt = native.a00.on_message(native.route['connection'], {
                    'platformChannelId': native.route['channel'], 'threadKey': native.route['thread'],
                    'authorId': native.route['sender'], 'platformMessageId': event['message_id'],
                    'replyTo': {'messageId': event['reply_to']}, 'text': event['text']},
                    event['received_at'])
                received = native.receipt
                native.inbound(event)
                self.assertEqual(received, native.receipt)
                with self.assertRaisesRegex(Rejected, 'INBOUND_CONFLICT'):
                    native.inbound(dict(event, text='revised'))
                slot['event'] = native.a00.tutor_response(native.route, native.receipt, ref)
                self.assertEqual(self.timing(7, 2, 5)['waiting_seconds'],
                                 slot['event']['timing']['waiting_seconds'])
                ref = s.learner_turn(ref)
            else:
                native.complete(output if kind == 'feedback' else ref,
                                status='prepared-message' if kind == 'feedback' else 'active')
                if kind == 'feedback':
                    native.message(s, 'feedback-1')
                    ref = native.a00.restore(native.route, native.receipt)['handoff']
        done = s.report(ref)
        self.assertEqual('completed', done['status'])
        report = json.loads(publication.read_published(s.delivery.root, done['report']['artifact_path']))
        self.assertEqual([], report['remaining_activities'])
        self.assertEqual(dict(elapsed_seconds=12, active_seconds=4, waiting_seconds=5,
                              unclassified_seconds=3), report['time'])
        self.assertEqual(2, len(report['exposure']))
        return s.delivery.root, done['report']

    def prepared_message(self, kind='participation_request', timing=None):
        plan = self.plan('adjust', True)
        slot = {}
        specialist = self.session(plan, slot)
        native = NativeBoundary(self.root(), self.f.registry, specialist, plan)
        checkpoint = specialist.start()
        packet = specialist.prepare(checkpoint)
        native.task('tutor', packet, specialist.delivery.root)
        native.receipt = native.a00.tutoring_started(native.route, native.receipt, native.now())
        native.tick()
        content = dict(activity=0, kind=kind, text='Durably prepared question',
                       knowledge=packet['packet']['activities'][0]['knowledge'], observations=[])
        state = native.a00.restore(native.route, native.receipt)
        output = specialist.prepare_output(checkpoint, dict(packet_sha256=packet['packet_sha256'],
            turn=content), timing or self.timing(1, None, None), state['session_id'])
        self.assertEqual([], specialist.recover(checkpoint)['turns'])
        native.complete(output, status='prepared-question' if kind == 'participation_request'
                        else 'prepared-message')
        native.receipt = native.a00.prepare_message(native.route, native.receipt, specialist)
        return native, specialist, slot, checkpoint, output

    def test_prepared_output_restart_delivery_finalization_and_early_response(self):
        native, specialist, slot, checkpoint, output = self.prepared_message()
        recovered = tutor.Session(specialist.delivery, specialist.execution,
                                  specialist.current_execution, specialist.external_response)
        self.assertEqual(output, recovered.prepare_output(checkpoint,
            recovered.recover_output(output)['response'], self.timing(1, None, None),
            native.a00.restore(native.route, native.receipt)['session_id']))
        with self.assertRaisesRegex(Rejected, 'NATIVE_RECEIPT'):
            native.a00.observe(native.route, native.receipt, 'uncertain', None, None)
        effect = native.dispatch(native.receipt)
        early = native.external('early', 'actual-outbound', 'Early external answer')
        native.receipt = native.a00.inbound(native.route, native.receipt, early)
        first = native.receipt
        self.assertEqual(first, native.a00.inbound(native.route, first, early))
        with self.assertRaisesRegex(Rejected, 'INBOUND_CONFLICT'):
            native.a00.inbound(native.route, first, dict(early, text='changed'))
        self.assertEqual([], specialist.recover(checkpoint)['turns'])
        with self.assertRaisesRegex(Rejected, 'TUTOR_DELIVERY'):
            native.a00.finalize_tutor_delivery(native.route, native.receipt, recovered)
        native.tick()
        native.observe('queued', 'actual-outbound')
        queued_at = native.now()
        native.observe('delivered', 'actual-outbound')
        self.assertEqual(native.receipt, native.a00.observe(native.route, native.receipt,
                         'queued', 'actual-outbound', queued_at))
        delivered_at = native.now()
        self.assertEqual(native.receipt, native.a00.observe(native.route, native.receipt,
                         'delivered', 'actual-outbound', delivered_at))
        with self.assertRaisesRegex(Rejected, 'NATIVE_RECEIPT'):
            native.a00.observe(native.route, native.receipt, 'delivered', 'conflicting', delivered_at)
        # A fresh process recovers prepared semantics after delivery, publishes A05,
        # then crashes before A00 records finalization. No semantic operation runs.
        restart = dict(registry=self.f.registry, execution=specialist.execution,
                       delivery=specialist.delivery.trusted_delivery(), prepared=output,
                       native_id='actual-outbound', timing=native.a00.restore(
                           native.route, native.receipt)['effect']['delivery_timing'])
        (specialist.delivery.root / 'reconcile-restart.json').write_bytes(encode(restart))
        program = '''
import json, sys
from pathlib import Path
from contracts.learning_plan.execution_custody import Received
from contracts.tutoring.continuous import Session
root = Path(sys.argv[1])
state = json.loads((root / 'reconcile-restart.json').read_bytes())
delivery = state['delivery']
received = Received(root, lambda: state['registry'], delivery['recipient_principal'],
                    delivery['target_root_id'], lambda: delivery)
session = Session(received, state['execution'], lambda: state['execution'], None)
assert session.recover_output(state['prepared'])['kind'] == 'prepared-tutor-output'
print(json.dumps(session.finalize_output(state['prepared'], state['native_id'], state['timing'])))
'''
        process = subprocess.run([sys.executable, '-B', '-c', program, str(specialist.delivery.root)],
                                 capture_output=True, text=True, timeout=60, check=True)
        published = json.loads(process.stdout)
        native.a00 = Conversation(native.a00.root, 'a05-tutor', native.now)
        state = native.a00.restore(native.route, native.receipt)
        self.assertEqual('delivered', state['effect']['status'])
        native.receipt = native.a00.finalize_tutor_delivery(native.route, native.receipt, recovered)
        slot['event'] = native.a00.tutor_response(native.route, native.receipt, published)
        self.assertEqual('early', slot['event']['event_id'])
        self.assertIsNone(slot['event']['timing']['waiting_seconds'])
        self.assertIsNone(recovered.recover(published)['turns'][-1]['active_seconds'])
        self.assertEqual(2, recovered.recover(published)['turns'][-1]['elapsed_seconds'])
        answered = recovered.learner_turn(published)
        self.assertEqual('Early external answer', recovered.recover(answered)['turns'][-1]['text'])

    def test_message_dispatch_and_finalization_require_current_authority_and_budget(self):
        native, specialist, slot, checkpoint, output = self.prepared_message('explanation')
        registry, receipt = native.a00.registry()
        grants = deepcopy(registry['grants'])
        next(g for g in grants if g['scope'] == 'messaging')['state'] = 'revoked'
        changed = native.a00.revise_registry(receipt, registry['identity'], registry['participants'], grants)
        with self.assertRaisesRegex(Rejected, 'INACTIVE'):
            native.dispatch(native.receipt)
        native.a00.revise_registry(changed, registry['identity'], registry['participants'], registry['grants'])
        native.dispatch(native.receipt)
        native.observe('delivered', 'actual-explanation')
        registry, receipt = native.a00.registry()
        grants = deepcopy(registry['grants'])
        next(g for g in grants if g['scope'] == 'tutoring')['state'] = 'revoked'
        changed = native.a00.revise_registry(receipt, registry['identity'], registry['participants'], grants)
        with self.assertRaisesRegex(Rejected, 'INACTIVE'):
            native.a00.finalize_tutor_delivery(native.route, native.receipt, specialist)
        native.a00.revise_registry(changed, registry['identity'], registry['participants'], registry['grants'])
        slot.pop('execution')
        with self.assertRaisesRegex(Rejected, 'REVOKED'):
            native.a00.finalize_tutor_delivery(native.route, native.receipt, specialist)
        slot['execution'] = specialist.execution
        native.tick(120)
        with self.assertRaisesRegex(Rejected, 'TIME_LIMIT'):
            native.a00.finalize_tutor_delivery(native.route, native.receipt, specialist)
        self.assertEqual([], specialist.recover(checkpoint)['turns'])
        self.assertEqual('prepared-tutor-output', specialist.recover_output(output)['kind'])

    def test_unmatched_early_quote_is_preserved_without_consuming_question(self):
        native, specialist, _, _, _ = self.prepared_message()
        native.dispatch(native.receipt)
        early = native.external('unmatched', 'unrelated-outbound', 'Unmatched early answer')
        native.receipt = native.a00.inbound(native.route, native.receipt, early)
        native.observe('delivered', 'actual-outbound')
        native.receipt = native.a00.finalize_tutor_delivery(native.route, native.receipt, specialist)
        state = native.a00.restore(native.route, native.receipt)
        self.assertEqual('waiting', state['effect']['status'])
        self.assertEqual(early, state['effect']['unmatched_response'])
        self.assertEqual({}, state['inbound'])
        correct = native.external('correct', 'actual-outbound', 'Correctly correlated answer')
        handoff = native.inbound(correct)
        self.assertEqual('Correctly correlated answer', handoff['text'])

    def test_unknown_preparation_times_are_preserved_and_effects_require_known_budget(self):
        unknown = self.timing(None, None, None)
        native, specialist, _, checkpoint, output = self.prepared_message(timing=unknown)
        self.assertEqual(unknown, specialist.recover_output(output)['timing'])
        native.a00.clock = lambda: None
        with self.assertRaisesRegex(Rejected, 'TIME_LIMIT'):
            native.dispatch(native.receipt)
        self.assertEqual([], specialist.recover(checkpoint)['turns'])
        native.a00.clock = native.now
        native.dispatch(native.receipt)
        native.observe('delivered', 'actual-outbound')
        native.receipt = native.a00.finalize_tutor_delivery(native.route, native.receipt, specialist)
        self.assertEqual(unknown, specialist.recover_output(output)['timing'])

    def test_expired_budget_prevents_message_dispatch(self):
        native, specialist, _, checkpoint, _ = self.prepared_message()
        native.tick(120)
        with self.assertRaisesRegex(Rejected, 'TIME_LIMIT'):
            native.dispatch(native.receipt)
        self.assertEqual([], specialist.recover(checkpoint)['turns'])

    def test_prepared_output_cannot_change_packet_session_or_predecessor(self):
        native, specialist, _, checkpoint, output = self.prepared_message()
        value = specialist.recover_output(output)
        with self.assertRaisesRegex(Rejected, 'PACKET'):
            specialist.prepare_output(checkpoint, dict(value['response'], packet_sha256='0'*64),
                                      value['timing'], value['conversation_session_id'])
        changed = deepcopy(value['response'])
        changed['turn']['text'] = 'A regenerated question'
        with self.assertRaisesRegex(Rejected, 'PUBLICATION_COLLISION'):
            specialist.prepare_output(checkpoint, changed, value['timing'], value['conversation_session_id'])
        with self.assertRaisesRegex(Rejected, 'PUBLICATION_COLLISION'):
            specialist.prepare_output(checkpoint, value['response'], value['timing'], 'other-session')

    def test_deferred_plan_is_inert(self):
        with self.assertRaisesRegex(Rejected, 'E_SESSION_NO_INTERVENTION'):
            self.session(self.plan('defer', False), {}).start()

    def test_null_intervention_is_inert(self):
        with self.assertRaisesRegex(Rejected, 'E_SESSION_NO_INTERVENTION'):
            self.session(self.plan('maintain', False), {}).start()

    def test_assessment_and_next_profile_and_plan(self):
        plan = self.plan('adjust', True)
        slot = {}
        session = self.session(plan, slot)
        native = NativeBoundary(self.root(), self.f.registry, session, plan)
        a05_root, exposure = self.complete_tutoring(plan, slot, session, native)
        received = self.receive(plan, 'a06-assessor')
        historical = self.f.fixture.t
        # Separately authorized originals for the existing A02 lineage verifier.
        for unit in historical.f.inputs:
            for source in unit['assignment']['sources']:
                for path in (source['catalog_path'], source['evidence_ref']['path']):
                    target = received.root / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes((historical.d.root / path).read_bytes())
            request = knowledge.prepare(received.root, unit['assignment'], unit['originals'],
                                        unit['data_class'], unit['review_authorization'])
            path = knowledge.artifact_path(request)
            publication.persist(received.root, path, (historical.d.root / path).read_bytes())
        assignment = deepcopy(historical.f.assignment)
        scope = deepcopy(historical.f.scope)
        for value in (assignment, scope):
            value.update(assignment_id='A120-independent', prospective=dict(
                authorization_id='A120-separate-assessment-grant', plan=plan['plan']))
        external = {}
        current = {'scope': deepcopy(scope)}
        d = diagnostic.Diagnostic(received.root, received.registry, received.principal, assignment,
            lambda: historical.f.inputs, assignment['evidence_status'], scope, continuous_delivery=received,
            submitted_response=lambda: external.get('response'), current_assessment_scope=lambda: current.get('scope'))
        generation = semantic_packets.execute(d, 'generation')
        data = generation['packet']['data']
        record = prospective.verified_plan(d)
        metric = record['adaptation']['experiment']['metric']
        self.assertEqual({key: metric[key] for key in
                          ('objective_id', 'construct', 'inclusion_rules', 'exclusion_rules')},
                         data['coverage_requirements'])
        self.assertEqual({'assignment', 'assignment_sha256', 'knowledge', 'curriculum',
                          'coverage_requirements'}, set(data))
        envelope = native.task('generate', generation, d.root)['packet']
        self.assertEqual({'agent', 'assignment', 'binding', 'input', 'delegation_limit'}, set(envelope))
        self.assertEqual(generation, json.loads(publication.read_published(d.root,
                         envelope['input']['artifact_path'])))
        keys = historical.generate(data['assignment'], data['knowledge'], data['curriculum'], counts=(1,))
        with self.assertRaisesRegex(Rejected, 'E_SEMANTIC_PACKET_DIGEST'):
            semantic_packets.execute(d, 'generation', dict(packet_sha256='stale', output=keys))
        instrument = semantic_packets.execute(d, 'generation',
            dict(packet_sha256=generation['packet_sha256'], output=keys))
        native.complete(d.recover()[1])
        response = dict(d.base, assessment_sha256=sha(encode(instrument)), answers={'q1': 'External fixture response'})
        with self.assertRaises(FileNotFoundError):
            d.submit(response)
        selection = semantic_packets.execute(d, 'selection')
        native.task('select', selection, d.root)
        with self.assertRaisesRegex(Rejected, 'CONVERSATION_STAGE'):
            native.a00.prepare_message(native.route, native.receipt, d)
        data = selection['packet']['data']
        frozen = semantic_packets.execute(d, 'selection', dict(packet_sha256=selection['packet_sha256'],
            output=historical.p.select(data['rubric'], data['rules'])))
        with self.assertRaisesRegex(Rejected, 'E_EXTERNAL_SUBMISSION'):
            d.submit(response)
        native.complete(prospective.verify(d))
        effect = native.message(d, 'assessment-1')
        self.assertEqual({'instructions', 'items'}, set(effect['packet']))
        self.assertEqual(frozen, effect['checkpoint_to_send'])
        native.tick()
        event = native.external('external-2', 'assessment-1', 'External fixture response')
        observed = native.inbound(event)
        external['response'] = dict(response, answers={'q1': observed['text']})
        current.pop('scope')
        with self.assertRaisesRegex(Rejected, 'E_CONTINUOUS_ASSESSMENT_AUTHORITY'):
            d.submit(response)
        current['scope'] = scope
        submitted = d.submit(response)
        digest = submitted['artifact_sha256']
        self.assertEqual({'keyset', 'responses', 'keyset_sha256', 'responses_sha256'},
                         set(d.grading_input(digest)))
        grading = semantic_packets.execute(d, 'grading', responses_sha256=digest)
        native.task('grade', grading, d.root)
        data = grading['packet']['data']
        result = semantic_packets.execute(d, 'grading', dict(packet_sha256=grading['packet_sha256'],
            output=historical.judge(data['keyset'], data['responses'])), responses_sha256=digest)
        native.complete(result)
        self.assertEqual(frozen, prospective.verify(d))
        # After blind grading, the custodian receives authorized procedural evidence
        # through a separate attachment. It was never visible in a grading packet.
        reference = exposure
        while reference is not None:
            payload = publication.read_published(a05_root, reference['artifact_path'])
            self.assertEqual(reference['artifact_sha256'], sha(payload))
            publication.persist(d.root, reference['artifact_path'], payload)
            artifact = json.loads(payload)
            reference = artifact.get('session', artifact.get('previous'))
        from contracts.learner_profile import prospective as analysis
        procedure = dict(binding=plan['binding'], authorization_id='A120-procedure',
                         source='caller-attested', references=dict(plan=plan['plan'],
                         membership=frozen['membership'], result=result['result'],
                         competency_evidence=result['competency_evidence']),
                         checks={key: dict(status='reported', evidence=[exposure] if key ==
                                 'intervention_exposure' else []) for key in
                                 analysis.SCHEMA['$defs']['procedural_evidence']['properties']['checks']['properties']},
                         limitations=['Controlled fixture only.'])
        data = encode(procedure)
        procedure_ref = dict(artifact_path='artifacts/procedure-' + sha(data) + '.json', artifact_sha256=sha(data))
        publication.persist(d.root, procedure_ref['artifact_path'], data)
        ref = custody.issue(d, result, frozen, procedure_ref, 'a06-assessor-root', 'a03-consumer', 'a03-owned')
        a03_root = self.root()
        delivery = self.transfer(d.root, a03_root, ref)
        a03 = custody.Received(a03_root, d.registry, 'a03-consumer', 'a03-owned', lambda: delivery)
        original = json.loads(publication.read_published(self.f.root, self.f.source['profile']['artifact_path']))
        native.task('analyse', delivery, a03_root)
        next_profile = a03.complete(lambda _: original['analysis'])
        native.complete(a03.complete(missing))
        self.assertEqual(self.f.source['profile'], next_profile['previous'])
        self.assertFalse(list(a03_root.rglob('answer-key.json')))
        ref = continuous.issue(a03, next_profile, 'a03-owned', 'a04-consumer', 'a04-owned')
        a04_delivery = self.transfer(a03_root, self.f.root, ref)
        a04 = continuous.Received(self.f.root, d.registry, 'a04-consumer', 'a04-owned',
                                  lambda: a04_delivery, self.f.authority)
        adaptation = a04.complete()
        native.task('adapt', adaptation, self.f.root)
        next_plan = a04.complete(self.f.response(adaptation, 'defer'))
        self.assertEqual(plan['plan'], next_plan['previous'])
        native.complete(a04.complete())
        self.assertEqual(next_plan, a04.complete())
        state = native.a00.restore(native.route, native.receipt)
        self.assertEqual('completed', state['stage'])
        self.assertEqual(next_plan, state['handoff'])
        (received.root / plan['plan']['artifact_path']).write_bytes(b'{}')
        with self.assertRaises(Rejected):
            prospective.verify(d)
