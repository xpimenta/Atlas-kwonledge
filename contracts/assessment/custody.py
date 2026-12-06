"""Bounded A06 evidence handoff. Native messaging owns delivery and authentication.

This module neither transports files nor authenticates an agent from a JSON claim.
The caller supplies current, externally authenticated delivery/authorization state.
"""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from ..extraction.contract import require, encode, decode, sha
from ..curriculum import publication
from ..identity import authorization

SCHEMA = json.loads(Path(__file__).with_name('custody-0.1.0.schema.json').read_text())
MAX_DOCUMENTS = 256


def validate(value):
    Draft202012Validator(SCHEMA).validate(value)


def issue(d, handoff, frozen, procedure, source_root_id, recipient_principal, target_root_id):
    """Run only within authorized A06 custody, after all publications exist."""
    from ..learner_profile import prospective as analyst
    from .diagnostic import Diagnostic
    require(isinstance(d, Diagnostic), 'E_CUSTODY_A06_REQUIRED')
    authorization.authorize(d.registry(), {**handoff['binding'], 'principal_id':recipient_principal, 'operation':'context.read'})
    snapshots = analyst.verify(d, handoff, frozen, procedure)
    sources, previous, context, _, resolved = snapshots
    references = [r for r in sources.values() if r is not None] + [previous]
    if d.continuous_delivery is not None:
        references.append(d.continuous_delivery.verified_receipt)
    documents = {}
    def add(reference):
        path = reference['artifact_path']
        require(Path(path).name not in ('answer-key.json', 'keyset.json'), 'E_CUSTODY_KEY')
        data = d.guard('context.read', lambda: publication.read_published(d.root, path))
        require(sha(data) == reference['artifact_sha256'], 'E_CUSTODY_DIGEST')
        value = decode(data, publication.MAX_BYTES)
        require('keys' not in value if isinstance(value, dict) else True, 'E_CUSTODY_KEY')
        require(path not in documents or documents[path] == reference, 'E_CUSTODY_CONFLICT')
        documents[path] = deepcopy(reference)
    for r in references:
        add(r)
    for path in resolved:
        data = d.guard('context.read', lambda: publication.read_published(d.root, path))
        add(dict(artifact_path=path, artifact_sha256=sha(data)))
    require(0 < len(documents) <= MAX_DOCUMENTS, 'E_CUSTODY_LIMIT')
    require(analyst.verify(d, handoff, frozen, procedure) == snapshots, 'E_CUSTODY_CHANGED')
    receipt = dict(contract_version='0.1.0', agent_id='A06', issuer_principal=d.principal,
                   recipient_principal=recipient_principal, source_root_id=source_root_id,
                   target_root_id=target_root_id, binding=handoff['binding'], handoff=handoff,
                   frozen=frozen, assessment_scope=deepcopy(d.scope_authorization), procedural_reference=procedure,
                   documents=[documents[k] for k in sorted(documents)],
                   attestation='A06-complete-assessment-rubric-grading-and-prior-chain-verified')
    validate(receipt)
    path = 'artifacts/custody/0.1.0/' + sha(encode(receipt)) + '.json'
    r = d.guard('artifact.persist', lambda: publication.persist(d.root, path, encode(receipt)))
    return {k:r[k] for k in ('artifact_path','artifact_sha256')}


class Received:
    """A03 receives only the allowlisted native transfer snapshot in its own root.

    trusted_delivery() must resolve the exact receipt, sender, recipient and root
    identities from trusted native/operator state, never from received file claims.
    Local artifact paths retain their original bytes; provenance scopes them to the
    source custodian. target_root_id is a trusted caller identity, not a path grant.
    """
    profile_version = '0.4.0'

    def __init__(self, root, registry, principal, target_root_id, trusted_delivery):
        self.root, self.registry, self.principal = Path(root), registry, principal
        self.target_root_id, self.trusted_delivery = target_root_id, trusted_delivery
        self.provenance = None

    def guard(self, operation, effect):
        return authorization.guarded(self.registry, {**self.binding, 'principal_id':self.principal,
                                     'operation':operation}, self.binding, effect)

    def load(self):
        delivery = deepcopy(self.trusted_delivery())
        require(set(delivery) == {'receipt','issuer_principal','recipient_principal','source_root_id','target_root_id','binding'}, 'E_CUSTODY_TRUST')
        require(delivery['recipient_principal'] == self.principal and delivery['target_root_id'] == self.target_root_id, 'E_CUSTODY_RECIPIENT')
        self.binding = deepcopy(delivery['binding'])
        reference = delivery['receipt']
        data = self.guard('context.read', lambda:publication.read_published(self.root, reference['artifact_path']))
        require(sha(data) == reference['artifact_sha256'], 'E_CUSTODY_DIGEST')
        receipt = decode(data, publication.MAX_BYTES); validate(receipt)
        require(all(receipt[k] == delivery[k] for k in delivery if k != 'receipt'), 'E_CUSTODY_TRUST')
        authorization.authorize(self.registry(), {**self.binding, 'principal_id':delivery['issuer_principal'], 'operation':'context.read'})
        paths = [r['artifact_path'] for r in receipt['documents']]
        require(len(paths) == len(set(paths)), 'E_CUSTODY_CONFLICT')
        require(all(Path(p).name not in ('answer-key.json','keyset.json') for p in paths), 'E_CUSTODY_KEY')
        provenance = dict(receipt=reference, issuer_principal=delivery['issuer_principal'],
                          source_root_id=delivery['source_root_id'], target_root_id=self.target_root_id,
                          verification='trusted-custodial-attestation;public-evidence-independently-checked')
        if self.provenance is not None:
            require(self.provenance == provenance, 'E_CUSTODY_CHANGED')
        self.provenance = provenance
        return receipt

    def verify_received(self, handoff, frozen, procedure):
        from ..learner_profile import prospective as analyst
        receipt = self.load()
        require((handoff, frozen, procedure) == (receipt['handoff'],receipt['frozen'],receipt['procedural_reference']), 'E_CUSTODY_INPUT')
        allowed = {r['artifact_path']:r for r in receipt['documents']}
        def read(reference):
            locator = {k:reference[k] for k in ('artifact_path','artifact_sha256')}
            require(allowed.get(reference['artifact_path']) == locator, 'E_CUSTODY_ALLOWLIST')
            data = self.guard('context.read', lambda:publication.read_published(self.root,reference['artifact_path']))
            require(sha(data) == reference['artifact_sha256'], 'E_CUSTODY_DIGEST')
            value = decode(data, publication.MAX_BYTES)
            require(not isinstance(value,dict) or 'keys' not in value, 'E_CUSTODY_KEY')
            return value
        result = read(handoff['result'])
        assignment = read(result['assignment'])
        from . import diagnostic
        from ..curriculum import multi_unit
        diagnostic.validate(receipt['assessment_scope'], 'scope-authorization', handoff['contract_version'])
        require(receipt['assessment_scope'] == {k:assignment[k] for k in receipt['assessment_scope']}, 'E_CUSTODY_SCOPE')
        multi_unit.authorize_reuse(self.registry, {**self.binding, 'principal_id':self.principal, 'operation':'context.read'}, assignment['curriculum_authorization']['units'])
        # Verify the full authorized snapshot, including uncited dependencies.
        for reference in receipt['documents']:
            read(reference)
        record = read(frozen['plan'])
        if record.get('contract_version') == '0.3.0':
            # Forward-only public compatibility; no A06 producer/key access.
            from ..learning_plan import continuous
            return analyst.interpret(read, handoff, frozen, procedure, record,
                                     continuous.validate, continuous.profile_schema)
        return analyst.interpret(read, handoff, frozen, procedure, record)

    def validate_profile(self, value, definition='profile'):
        schema = json.loads(Path(__file__).parents[1].joinpath('learner_profile/learner-profile-0.4.0.schema.json').read_text())
        Draft202012Validator({'$ref':'#/$defs/'+definition,'$defs':schema['$defs']}).validate(value)

    def complete(self, analyze):
        from ..learner_profile import prospective as analyst
        receipt = self.load()
        return analyst.complete(self, receipt['handoff'], receipt['frozen'], receipt['procedural_reference'], analyze)
