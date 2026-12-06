"""Offline custody and asynchronous A04 regression; no native execution."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import shutil
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from jsonschema import Draft202012Validator
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'learner_profile'))
import test_custody as fixture
from contracts.learning_plan import continuous as C
from contracts.curriculum import publication
from contracts.extraction.contract import encode, sha, Rejected


class ContinuousTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Build the unchanged historical chain once; every test gets independent
        # registry state and a private copy of the exact authorized A04 snapshot.
        f=fixture.CustodyTests();f.setUp();cls.addClassCleanup(f.doCleanups)
        f.transfer();source=f.consumer.complete(f.analyze)
        grant=deepcopy(f.d.registry()['grants'][0]);grant['principal_id']='a04-consumer'
        f.d.registry()['grants'].append(grant)
        reference=C.issue(f.consumer,source,'a03-owned','a04-consumer','a04-owned')
        receipt=json.loads(publication.read_published(f.out,reference['artifact_path']))
        temporary=tempfile.TemporaryDirectory();cls.addClassCleanup(temporary.cleanup)
        cls.template=Path(temporary.name).resolve()
        for r in [reference]+receipt['documents']:
            publication.persist(cls.template,r['artifact_path'],publication.read_published(f.out,r['artifact_path']))
        cls.fixture=f;cls.source_template=source;cls.reference_template=reference
        cls.registry_template=deepcopy(f.d.registry())

    def setUp(self):
        temporary=tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name).resolve()
        shutil.copytree(self.template,self.root,dirs_exist_ok=True)
        self.registry=deepcopy(self.registry_template)
        self.f=SimpleNamespace(out=self.fixture.out,d=SimpleNamespace(root=self.fixture.d.root,registry=lambda:self.registry))
        self.source=deepcopy(self.source_template);self.reference=deepcopy(self.reference_template)
        self.delivery=dict(receipt=self.reference,issuer_principal='a03-consumer',recipient_principal='a04-consumer',source_root_id='a03-owned',target_root_id='a04-owned',binding=self.source['binding'])
        self.authority=dict(authorization_id='synthetic-A118',binding=self.source['binding'],allowed_decisions=['maintain','adjust','replace','defer'],intervention_allowed=False,minutes=0)
        self.c=C.Received(self.root,self.f.d.registry,'a04-consumer','a04-owned',lambda:deepcopy(self.delivery),self.authority)

    def response(self,prepared,decision='maintain'):
        packet=prepared['packet'];self.assertNotIn('$ref',json.dumps(packet['output_schema']))
        self.assertNotIn('"keys":',json.dumps(packet))
        claim=dict(text='Evidence insufficient to infer effectiveness; independent coverage and procedure required',support=[dict(artifact='profile',pointer='/experiment')])
        previous=packet['data']['previous']['adaptation']
        adaptation=deepcopy(previous)
        adaptation.update(decision=decision,rationale=deepcopy(claim),uncertainties=[deepcopy(claim)],evidence_requirements=[deepcopy(claim)],intervention=None,strategy_elements=[dict(previous_pointer='/adaptation/priorities',action='change' if decision in ('adjust','replace') else 'preserve',rationale=deepcopy(claim))])
        for priority in adaptation['priorities']:priority['rationale']=deepcopy(claim)
        adaptation['experiment']['hypothesis']=deepcopy(claim)
        Draft202012Validator(packet['output_schema']).validate(adaptation)
        return dict(packet_sha256=prepared['packet_sha256'],adaptation=adaptation)

    def test_async_separate_workspaces_history_and_recovery(self):
        before={p:p.read_bytes() for root in (self.f.out,self.f.d.root) for p in root.rglob('*.json')}
        original=publication.read_published
        def confined(root,path):
            self.assertEqual(self.root,Path(root));self.assertNotIn(Path(path).name,('answer-key.json','keyset.json'))
            return original(root,path)
        with patch.object(publication,'read_published',confined):
            prepared=self.c.complete();h=self.c.complete(self.response(prepared))
            fresh=C.Received(self.root,self.f.d.registry,'a04-consumer','a04-owned',lambda:self.delivery,self.authority)
            self.assertEqual(h,fresh.complete())
        r=json.loads(original(self.root,h['plan']['artifact_path']))
        self.assertEqual((1,1),(r['previous_metric']['numerator'],r['previous_metric']['denominator']))
        self.assertEqual('unevaluable',r['previous_experiment']['status'])
        self.assertEqual(prepared['packet']['data']['profile']['sources']['plan'],r['previous'])
        for p,data in before.items():self.assertEqual(data,p.read_bytes())
        for name,value in [('registry',self.f.d.registry()),('delivery',self.delivery),('authority',self.authority)]:
            (self.root/(name+'.json')).write_bytes(encode(value))
        script="""import json,sys
from pathlib import Path
from contracts.learning_plan.continuous import Received
root=Path(sys.argv[1])
def load(name):return json.loads((root/(name+'.json')).read_text())
c=Received(root,lambda:load('registry'),'a04-consumer','a04-owned',lambda:load('delivery'),load('authority'))
print(json.dumps(c.complete()))
"""
        process=subprocess.run([sys.executable,'-B','-c',script,str(self.root)],capture_output=True,timeout=60)
        self.assertEqual(0,process.returncode,process.stderr.decode())
        self.assertEqual(h,json.loads(process.stdout))

    def test_decisions_and_insufficient_evidence(self):
        for decision in ('maintain','adjust','replace','defer'):
            self.c.authority['authorization_id']=decision
            p=self.c.complete();h=self.c.complete(self.response(p,decision))
            self.assertIn('execution-blocked',h['downstream'])

    def test_digest_and_authority(self):
        p=self.c.complete();r=self.response(p);r['packet_sha256']='0'*64
        with self.assertRaises(Rejected):self.c.complete(r)
        self.c.authority['allowed_decisions']=['defer']
        p=self.c.complete()
        with self.assertRaises(Rejected):self.c.complete(self.response(p))

    def test_revocation_and_operations(self):
        p=self.c.complete();self.c.complete(self.response(p))
        grant=self.f.d.registry()['grants'][-1]
        for op in ('context.read','learner.process','artifact.persist','knowledge.reuse'):
            self.c.authority['authorization_id']='synthetic-A118'
            saved=list(grant['operations']);grant['operations'].remove(op)
            with self.subTest(op=op):
                # learner.process applies when new semantics are prepared, not recovery.
                if op=='learner.process':self.c.authority['authorization_id']='new'
                with self.assertRaises(Rejected):self.c.complete()
            grant['operations'][:]=saved
        grant['state']='revoked'
        with self.assertRaises(Rejected):self.c.complete()

    def test_delivery_provenance_and_corruption(self):
        self.delivery['issuer_principal']='forged'
        with self.assertRaises(Rejected):self.c.complete()
        self.delivery['issuer_principal']='a03-consumer'
        receipt=json.loads(publication.read_published(self.root,self.reference['artifact_path']))
        receipt['source']['previous']['artifact_sha256']='0'*64
        data=encode(receipt);path='artifacts/synthetic-wrong-predecessor.json'
        publication.persist(self.root,path,data)
        self.delivery['receipt']=dict(artifact_path=path,artifact_sha256=sha(data))
        with self.assertRaises(Rejected):self.c.complete()
        self.delivery['receipt']=self.reference
        path=self.root/self.source['profile']['artifact_path'];path.write_bytes(b'{}')
        with self.assertRaises(Rejected):self.c.complete()

    def test_lost_ack(self):
        p=self.c.complete();response=self.response(p);persist=publication.persist
        def fail(root,path,data):
            result=persist(root,path,data)
            if path.startswith('artifacts/learning-plan/0.3.0/'):raise OSError('lost ack')
            return result
        with patch.object(publication,'persist',fail),self.assertRaises(OSError):self.c.complete(response)
        self.assertEqual('LearningPlanUpdated',self.c.complete()['event'])

    def test_successive_adaptive_predecessor(self):
        # Synthetic future A06/A03 public projection. This does not implement or
        # execute those consumers; it exercises A04 against their exact contracts.
        from contracts.assessment import custody
        from contracts.learner_profile import prospective
        p=self.c.complete();first=self.c.complete(self.response(p))
        old_profile=p['packet']['data']['profile']
        old_plan=old_profile['sources']['plan']
        docs={path:deepcopy(value) for path,value in p['packet']['resolved_references'].items()}
        upstream=deepcopy(docs[self.source['custody']['receipt']['artifact_path']])
        old_id=upstream['handoff']['assignment_id'];new_id='A118-next-assessment'
        prefix='artifacts/assessment/'+upstream['handoff']['contract_version']+'/'
        changes={}
        def store(value, path=None):
            data=encode(value);path=path or 'artifacts/synthetic-next/'+sha(data)+'.json'
            publication.persist(self.root,path,data)
            docs[path]=deepcopy(value)
            return dict(artifact_path=path,artifact_sha256=sha(data))
        def rewrite(value):
            if isinstance(value,list):return [rewrite(v) for v in value]
            if not isinstance(value,dict):return new_id if value==old_id else value
            if 'artifact_path' in value and 'artifact_sha256' in value:
                ref={k:value[k] for k in ('artifact_path','artifact_sha256')}
                if ref==old_plan:return first['plan']
                path=ref['artifact_path']
                if path.startswith(prefix) and '/'+old_id+'/' in path:
                    newpath=path.replace('/'+old_id+'/','/'+new_id+'/')
                    if path not in changes:
                        if path in docs:
                            rewritten=rewrite(docs[path])
                            # Responses bind the assessment through a bare digest.
                            if path.endswith('/responses.json'):
                                assessment=next(r for r in upstream['documents'] if r['artifact_path'].endswith('/'+old_id+'/assessment.json'))
                                rewritten['assessment_sha256']=rewrite(assessment)['artifact_sha256']
                            changes[path]=store(rewritten,newpath)
                        else:changes[path]=dict(artifact_path=newpath,artifact_sha256=ref['artifact_sha256'])
                    return changes[path]
                return deepcopy(value)
            return {k:rewrite(v) for k,v in value.items()}
        handoff=rewrite(upstream['handoff']);frozen=rewrite(upstream['frozen'])
        previous=json.loads(publication.read_published(self.root,first['plan']['artifact_path']))
        docs[first['plan']['artifact_path']]=deepcopy(previous)
        def read(ref):return docs[ref['artifact_path']]
        verified=prospective.interpret(read,handoff,frozen,None,previous,C.validate,C.profile_schema)
        sources,prior,data,experiment,_=verified
        self.assertEqual(self.source['profile'],prior)
        upstream.update(handoff=handoff,frozen=frozen,procedural_reference=None,assessment_scope=rewrite(upstream['assessment_scope']))
        upstream['documents']=[dict(artifact_path=path,artifact_sha256=sha(encode(value))) for path,value in sorted(docs.items())]
        # Include first publication and old profile for the complete history.
        custody.validate(upstream)
        a06=store(upstream)
        # A03 consumes the authorized future projection in its own workspace,
        # publishes its own 0.4.0 profile and verifies it before issuing to A04.
        for path,value in docs.items():
            publication.persist(self.f.out,path,encode(value))
        publication.persist(self.f.out,first['plan']['artifact_path'],publication.read_published(self.root,first['plan']['artifact_path']))
        delivery=dict(receipt=a06,issuer_principal=upstream['issuer_principal'],recipient_principal='a03-consumer',source_root_id='a06-custody',target_root_id='a03-owned',binding=self.source['binding'])
        a03=custody.Received(self.f.out,self.f.d.registry,'a03-consumer','a03-owned',lambda:delivery)
        source=a03.complete(lambda _:deepcopy(old_profile['analysis']))
        reference=C.issue(a03,source,'a03-owned','a04-consumer','a04-owned')
        receipt=json.loads(publication.read_published(self.f.out,reference['artifact_path']))
        for ref in [reference]+receipt['documents']:
            publication.persist(self.root,ref['artifact_path'],publication.read_published(self.f.out,ref['artifact_path']))
        self.delivery['receipt']=reference
        prepared=self.c.complete();second=self.c.complete(self.response(prepared,'defer'))
        self.assertEqual(first['plan'],second['previous'])
        self.assertEqual(second,self.c.complete())
        self.assertEqual(previous,json.loads(publication.read_published(self.root,first['plan']['artifact_path'])))

    def test_invalid_scope_elements_and_intervention(self):
        p=self.c.complete();valid=self.response(p)
        mutations=[lambda r:r['adaptation']['priorities'][0].update(objective_id='uncovered'),
                   lambda r:r['adaptation']['strategy_elements'][0].update(previous_pointer='/draft/method'),
                   lambda r:r['adaptation'].update(decision='replace'),
                   lambda r:r['adaptation']['experiment']['metric'].update(observed_outcomes=[True]),
                   lambda r:r['adaptation'].update(intervention=dict(minutes=1,activities=[dict(objective_id=r['adaptation']['priorities'][0]['objective_id'],instruction='synthetic',minutes=1,knowledge=r['adaptation']['priorities'][0]['knowledge'])]))]
        from jsonschema import ValidationError
        for mutate in mutations:
            r=deepcopy(valid);mutate(r)
            with self.assertRaises((Rejected,ValidationError)):self.c.complete(r)
        # No bad output created a durable plan or changed the prepared packet.
        self.assertEqual(p,self.c.complete())

    def test_missing_evidence_and_stale_packet(self):
        p=self.c.complete();r=self.response(p)
        self.c.authority['authorization_id']='new-authorization'
        with self.assertRaises(Rejected):self.c.complete(r)
        (self.root/self.source['profile']['artifact_path']).unlink()
        with self.assertRaises(FileNotFoundError):self.c.complete()
