"""Synthetic native-transfer simulation; no OpenBot execution or permission claim."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import test_prospective_analysis as fixture
from contracts.assessment import custody
from contracts.curriculum import publication
from contracts.extraction.contract import Rejected, encode, sha


class CustodyTests(unittest.TestCase):
    setUp = fixture.ProspectiveAnalysisTests.setUp
    analyze = fixture.ProspectiveAnalysisTests.analyze
    def transfer(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.out = Path(temporary.name).resolve()
        grant=deepcopy(self.d.registry()['grants'][0]);grant['principal_id']='a03-consumer'
        self.d.registry()['grants'].append(grant)
        self.reference = custody.issue(self.d,self.handoff,self.frozen,self.procedure,'a06-custody','a03-consumer','a03-owned')
        receipt = json.loads(publication.read_published(self.d.root,self.reference['artifact_path']))
        for ref in [self.reference]+receipt['documents']:
            publication.persist(self.out,ref['artifact_path'],publication.read_published(self.d.root,ref['artifact_path']))
        self.delivery = dict(receipt=self.reference,issuer_principal=self.d.principal,recipient_principal='a03-consumer',source_root_id='a06-custody',target_root_id='a03-owned',binding=self.handoff['binding'])
        self.consumer = custody.Received(self.out,self.d.registry,'a03-consumer','a03-owned',lambda:deepcopy(self.delivery))
        return receipt

    def test_separate_roots_forbidden_keys_and_recovery(self):
        receipt=self.transfer()
        original=publication.read_published
        before={p:p.read_bytes() for p in self.d.root.rglob('*') if p.is_file()}
        def confined(root,path):
            self.assertEqual(self.out,Path(root))
            self.assertNotIn(Path(path).name,('answer-key.json','keyset.json'))
            return original(root,path)
        persist=publication.persist
        def confined_write(root,path,data):
            self.assertEqual(self.out,Path(root))
            return persist(root,path,data)
        with patch.object(publication,'read_published',confined), patch.object(publication,'persist',confined_write):
            h=self.consumer.complete(self.analyze)
            self.assertEqual(h,self.consumer.complete(lambda _:self.fail('semantic retry')))
        self.assertEqual('0.4.0',h['contract_version'])
        self.assertTrue((self.out/h['profile']['artifact_path']).exists())
        for p,data in before.items():self.assertEqual(data,p.read_bytes())
        self.assertFalse(any(p.name=='answer-key.json' for p in self.out.rglob('*')))
        for name,value in [('registry',self.d.registry()),('delivery',self.delivery)]:
            (self.out/(name+'.json')).write_bytes(encode(value))
        script='''import json,sys
from pathlib import Path
from contracts.assessment.custody import Received
p=Path(sys.argv[1])
def load(n):return json.loads((p/(n+'.json')).read_text())
def fail(_):raise AssertionError('semantic recovery')
r=Received(p,lambda:load('registry'),'a03-consumer','a03-owned',lambda:load('delivery'))
print(json.dumps(r.complete(fail)))
'''
        process=subprocess.run([sys.executable,'-B','-c',script,str(self.out)],capture_output=True,timeout=60)
        self.assertEqual(0,process.returncode,process.stderr.decode())
        self.assertEqual(h,json.loads(process.stdout))

    def test_custody_missing_publication_never_repairs(self):
        p=self.d.root/self.handoff['competency_evidence']['artifact_path'];p.unlink()
        with self.assertRaises(FileNotFoundError):self.transfer()
        self.assertFalse(p.exists())

    def test_changed_projection_and_missing_transfer(self):
        receipt=self.transfer()
        p=self.out/self.handoff['result']['artifact_path'];data=p.read_bytes();p.write_bytes(b'{}')
        with self.assertRaises(Rejected):self.consumer.complete(self.analyze)
        p.write_bytes(data)
        # Even an authenticated new custodian receipt cannot bypass downstream
        # membership arithmetic by providing internally inconsistent evidence.
        member_path=self.out/self.frozen['membership']['artifact_path']
        member=json.loads(member_path.read_bytes());member['denominator']+=1
        member_path.write_bytes(encode(member))
        changed_ref={**self.frozen['membership'],'artifact_sha256':sha(encode(member))}
        receipt['frozen']['membership']=changed_ref
        receipt['frozen']['denominator']=member['denominator']
        receipt['documents']=[changed_ref if r['artifact_path']==changed_ref['artifact_path'] else r for r in receipt['documents']]
        reference={'artifact_path':'artifacts/custody/0.1.0/'+sha(encode(receipt))+'.json','artifact_sha256':sha(encode(receipt))}
        publication.persist(self.out,reference['artifact_path'],encode(receipt))
        self.delivery['receipt']=reference
        fresh=custody.Received(self.out,self.d.registry,'a03-consumer','a03-owned',lambda:deepcopy(self.delivery))
        with self.assertRaisesRegex(Rejected,'E_ANALYST_MEMBERSHIP'):fresh.complete(self.analyze)
        member_path.write_bytes(publication.read_published(self.d.root,self.frozen['membership']['artifact_path']))
        self.delivery['receipt']=self.reference
        p.unlink()
        with self.assertRaises(FileNotFoundError):self.consumer.complete(self.analyze)
        self.assertEqual(0,self.calls)

    def test_trust_recipient_and_root_failures(self):
        self.transfer()
        for key in ('issuer_principal','recipient_principal','source_root_id','target_root_id'):
            before=self.delivery[key];self.delivery[key]='unauthorized'
            with self.assertRaises(Rejected):self.consumer.complete(self.analyze)
            self.delivery[key]=before
        self.assertEqual(0,self.calls)

    def test_changed_projection_during_turn(self):
        self.transfer()
        def mutate(packet):
            result=self.analyze(packet)
            (self.out/self.frozen['membership']['artifact_path']).write_bytes(b'{}')
            return result
        with self.assertRaises(Rejected):self.consumer.complete(mutate)
        self.assertFalse(list(self.out.glob('artifacts/learner-profile/0.4.0/*.json')))

    def test_revocation_at_destination(self):
        self.transfer()
        for principal in (self.d.principal, 'a03-consumer'):
            grant=next(g for g in self.d.registry()['grants'] if g['principal_id']==principal)
            grant['state']='revoked'
            with self.assertRaises(Rejected):self.consumer.complete(self.analyze)
            grant['state']='active'
        self.assertEqual(0,self.calls)
