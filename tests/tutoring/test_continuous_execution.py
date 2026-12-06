"""Complete offline cycle using separate custody roots and external input doubles."""
from copy import deepcopy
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
                             timing=self.timing(10, 2, 8), event_id='external-1')
        resumed = fresh.learner_turn(waiting)
        self.assertEqual('active', s.recover(resumed)['status'])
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
        self.assertEqual(original, before.read_bytes())
        continued = fresh.resume(stopped, 'Authorized resumption', self.timing(15, 2, 8), 'resume')
        self.assertEqual('active', fresh.recover(continued)['status'])
        self.assertEqual(report, fresh.report(stopped))
        slot.pop('execution')
        with self.assertRaisesRegex(Rejected, 'REVOKED'):
            fresh.recover(stopped)

    def complete_tutoring(self, plan):
        slot = {}
        s = self.session(plan, slot)
        ref = s.start()
        for kind, timing in [('participation_request', self.timing(2, 2, 0)),
                             ('feedback', self.timing(10, 4, 5)),
                             ('activity_completed', self.timing(11, 4, 5)),
                             ('completion', self.timing(12, 4, 5))]:
            prepared = s.prepare(ref)
            content = dict(activity=0, kind=kind, text='Fixture ' + kind,
                           knowledge=prepared['packet']['activities'][0]['knowledge'], observations=[])
            ref = s.tutor_turn(ref, dict(packet_sha256=prepared['packet_sha256'], turn=content), timing, kind)
            if kind == 'participation_request':
                slot['event'] = dict(checkpoint=ref, binding=plan['binding'], text='External submitted reply',
                                     timing=self.timing(7, 2, 5), event_id='external')
                ref = s.learner_turn(ref)
        done = s.report(ref)
        self.assertEqual('completed', done['status'])
        report = json.loads(publication.read_published(s.delivery.root, done['report']['artifact_path']))
        self.assertEqual([], report['remaining_activities'])
        self.assertEqual(dict(elapsed_seconds=12, active_seconds=4, waiting_seconds=5,
                              unclassified_seconds=3), report['time'])
        self.assertEqual(2, len(report['exposure']))
        return s.delivery.root, done['report']

    def test_deferred_plan_is_inert(self):
        with self.assertRaisesRegex(Rejected, 'E_SESSION_NO_INTERVENTION'):
            self.session(self.plan('defer', False), {}).start()

    def test_null_intervention_is_inert(self):
        with self.assertRaisesRegex(Rejected, 'E_SESSION_NO_INTERVENTION'):
            self.session(self.plan('maintain', False), {}).start()

    def test_assessment_and_next_profile_and_plan(self):
        plan = self.plan('adjust', True)
        a05_root, exposure = self.complete_tutoring(plan)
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
        keys = historical.generate(data['assignment'], data['knowledge'], data['curriculum'], counts=(1,))
        with self.assertRaisesRegex(Rejected, 'E_SEMANTIC_PACKET_DIGEST'):
            semantic_packets.execute(d, 'generation', dict(packet_sha256='stale', output=keys))
        instrument = semantic_packets.execute(d, 'generation',
            dict(packet_sha256=generation['packet_sha256'], output=keys))
        response = dict(d.base, assessment_sha256=sha(encode(instrument)), answers={'q1': 'External fixture response'})
        with self.assertRaises(FileNotFoundError):
            d.submit(response)
        selection = semantic_packets.execute(d, 'selection')
        data = selection['packet']['data']
        frozen = semantic_packets.execute(d, 'selection', dict(packet_sha256=selection['packet_sha256'],
            output=historical.p.select(data['rubric'], data['rules'])))
        with self.assertRaisesRegex(Rejected, 'E_EXTERNAL_SUBMISSION'):
            d.submit(response)
        external['response'] = deepcopy(response)
        current.pop('scope')
        with self.assertRaisesRegex(Rejected, 'E_CONTINUOUS_ASSESSMENT_AUTHORITY'):
            d.submit(response)
        current['scope'] = scope
        submitted = d.submit(response)
        digest = submitted['artifact_sha256']
        self.assertEqual({'keyset', 'responses', 'keyset_sha256', 'responses_sha256'},
                         set(d.grading_input(digest)))
        grading = semantic_packets.execute(d, 'grading', responses_sha256=digest)
        data = grading['packet']['data']
        result = semantic_packets.execute(d, 'grading', dict(packet_sha256=grading['packet_sha256'],
            output=historical.judge(data['keyset'], data['responses'])), responses_sha256=digest)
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
        next_profile = a03.complete(lambda _: original['analysis'])
        self.assertEqual(self.f.source['profile'], next_profile['previous'])
        self.assertFalse(list(a03_root.rglob('answer-key.json')))
        ref = continuous.issue(a03, next_profile, 'a03-owned', 'a04-consumer', 'a04-owned')
        a04_delivery = self.transfer(a03_root, self.f.root, ref)
        a04 = continuous.Received(self.f.root, d.registry, 'a04-consumer', 'a04-owned',
                                  lambda: a04_delivery, self.f.authority)
        next_plan = a04.complete(self.f.response(a04.complete(), 'defer'))
        self.assertEqual(plan['plan'], next_plan['previous'])
        self.assertEqual(next_plan, a04.complete())
        (received.root / plan['plan']['artifact_path']).write_bytes(b'{}')
        with self.assertRaises(Rejected):
            prospective.verify(d)
