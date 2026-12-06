"""Existing native attachment custody pattern for A04 continuous publications."""
from copy import deepcopy
import json
from pathlib import Path

from jsonschema import Draft202012Validator

from . import continuous
from ..assessment.custody import MAX_DOCUMENTS
from ..curriculum import multi_unit, publication
from ..extraction.contract import decode, encode, require, sha
from ..identity import authorization


SCHEMA = json.loads(Path(__file__).with_name('execution-custody-0.1.0.schema.json').read_text())
VALIDATOR = Draft202012Validator(SCHEMA)


def issue(producer, handoff, recipient_principal, target_root_id):
    require(isinstance(producer, continuous.Received), 'E_A04_PRODUCER')
    continuous.validate(handoff, 'adaptive_handoff')
    require(producer.complete() == handoff, 'E_A04_PUBLICATION')
    _, packet = producer.prepare()
    binding = handoff['binding']
    authorization.authorize(producer.registry(), {**binding, 'principal_id': recipient_principal,
                                                   'operation': 'context.read'})
    documents = [dict(artifact_path=path, artifact_sha256=sha(encode(value)))
                 for path, value in sorted(packet['resolved_references'].items())]
    documents.append(handoff['plan'])
    require(len(documents) <= MAX_DOCUMENTS, 'E_CUSTODY_LIMIT')
    receipt = dict(contract_version='0.1.0', agent_id='A04', binding=binding,
                   handoff=handoff, documents=documents, issuer_principal=producer.principal,
                   recipient_principal=recipient_principal, source_root_id=producer.target_root_id,
                   target_root_id=target_root_id)
    VALIDATOR.validate(receipt)
    require(receipt['source_root_id'] != target_root_id, 'E_CUSTODY_RECIPIENT')
    path = 'artifacts/custody/a04/0.1.0/' + sha(encode(receipt)) + '.json'
    saved = producer.guard('artifact.persist', lambda: publication.persist(producer.root, path, encode(receipt)))
    return {k: saved[k] for k in ('artifact_path', 'artifact_sha256')}


class Received:
    def __init__(self, root, registry, principal, target_root_id, trusted_delivery):
        self.root, self.registry, self.principal = Path(root), registry, principal
        self.target_root_id, self.trusted_delivery = target_root_id, trusted_delivery
        self.verified_receipt = None

    def load(self, reference=None):
        delivery = deepcopy(self.trusted_delivery())
        require(set(delivery) == {'receipt', 'issuer_principal', 'recipient_principal',
                                 'source_root_id', 'target_root_id', 'binding'}, 'E_CUSTODY_TRUST')
        require(delivery['recipient_principal'] == self.principal and
                delivery['target_root_id'] == self.target_root_id and
                delivery['source_root_id'] != self.target_root_id, 'E_CUSTODY_RECIPIENT')
        require(self.verified_receipt is None or self.verified_receipt == delivery['receipt'], 'E_CUSTODY_CHANGED')
        binding = delivery['binding']
        request = {**binding, 'principal_id': self.principal, 'operation': 'context.read'}
        authorization.authorize(self.registry(), {**request, 'principal_id': delivery['issuer_principal']})

        def read(ref):
            path = ref['artifact_path']
            require(Path(path).name not in ('answer-key.json', 'keyset.json'), 'E_CUSTODY_KEY')
            data = authorization.guarded(self.registry, request, binding,
                                         lambda: publication.read_published(self.root, path))
            require(sha(data) == ref['artifact_sha256'], 'E_CUSTODY_DIGEST')
            value = decode(data, publication.MAX_BYTES)
            require(not isinstance(value, dict) or 'keys' not in value, 'E_CUSTODY_KEY')
            return value

        receipt = read(delivery['receipt'])
        VALIDATOR.validate(receipt)
        require(all(receipt[k] == v for k, v in delivery.items() if k != 'receipt'), 'E_CUSTODY_TRUST')
        handoff = receipt['handoff']
        continuous.validate(handoff, 'adaptive_handoff')
        require(handoff['binding'] == binding and (reference is None or reference == handoff['plan']),
                'E_A04_HANDOFF')
        allowed = {r['artifact_path']: r for r in receipt['documents']}
        require(0 < len(allowed) == len(receipt['documents']) <= MAX_DOCUMENTS, 'E_CUSTODY_LIMIT')
        for ref in (handoff['plan'], handoff['previous']):
            require(allowed.get(ref['artifact_path']) == ref, 'E_CUSTODY_ALLOWLIST')
        documents = {path: read(ref) for path, ref in allowed.items()}
        record = documents[handoff['plan']['artifact_path']]
        continuous.validate(record)
        require(record['binding'] == binding and record['previous'] == handoff['previous'], 'E_A04_BINDING')
        for ref in (record['source']['profile'], record['source']['custody']['receipt']):
            require(allowed.get(ref['artifact_path']) == ref, 'E_CUSTODY_ALLOWLIST')
        profile = documents[record['source']['profile']['artifact_path']]
        continuous.profile_schema(profile)
        require(profile['binding'] == binding and profile['sources']['plan'] == record['previous'],
                'E_A04_PROFILE_BINDING')
        previous = documents[record['previous']['artifact_path']]
        (continuous.validate if previous['contract_version'] == '0.3.0' else continuous.adaptive.validate)(previous)
        require(previous['binding'] == binding and previous['curriculum'] == record['curriculum'], 'E_A04_PREDECESSOR')
        curriculum_ref = record['curriculum']
        path = curriculum_ref['artifact_path']
        require(allowed.get(path) == curriculum_ref, 'E_CUSTODY_ALLOWLIST')
        multi_unit.validate(documents[path])
        self.verified_receipt = deepcopy(delivery['receipt'])
        return handoff, record, documents
