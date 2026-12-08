"""Offline logical authorization; the caller supplies trusted current state and principal."""
from copy import deepcopy
from pathlib import Path
import json
from jsonschema import Draft202012Validator
from ..extraction.contract import require

VERSION = '0.1.0'
SCHEMAS = {version: json.loads(Path(__file__).with_name(f'identity-{version}.schema.json').read_text())
           for version in ('0.1.0', '0.2.0')}
SCHEMA = SCHEMAS[VERSION]  # Historical consumers retain the 0.1.0 schema surface.

def validate(value, definition):
    version = value.get('contract_version', VERSION) if isinstance(value, dict) else VERSION
    schema = SCHEMAS.get(version)
    require(schema is not None, 'E_IDENTITY_VERSION')
    Draft202012Validator({'$ref': '#/$defs/' + definition, '$defs': schema['$defs']}).validate(value)

def one(rows):
    require(len(rows) == 1, 'E_BINDING_UNRESOLVED_OR_AMBIGUOUS')
    require(rows[0]['state'] == 'active', 'E_BINDING_INACTIVE')
    return rows[0]

def authorize(registry, request):
    validate(registry, 'registry')
    validate(request, 'request')
    learner = request['learner_id']
    goal = request['goal_id']
    one([r for r in registry['learners'] if r['learner_id'] == learner])
    owner = one([r for r in registry['goals'] if r['goal_id'] == goal])
    require(owner['learner_id'] == learner, 'E_GOAL_OWNER')
    grant = one([r for r in registry['grants'] if all(r[k] == request[k] for k in ('principal_id', 'learner_id', 'goal_id'))])
    require(request['operation'] in grant['operations'], 'E_OPERATION_DENIED')
    return {'contract_version': VERSION, 'learner_id': learner, 'goal_id': goal}

def guarded(current_registry, request, resource_binding, effect):
    """Recheck immediately before a caller-provided read, process or persist effect."""
    validate(resource_binding, 'binding')
    binding = authorize(current_registry(), request)
    require(binding == resource_binding, 'E_RESOURCE_OWNER')
    return effect()

def persist(current_registry, request, envelope, writer):
    validate(envelope, 'envelope')
    require(request['operation'] == 'artifact.persist', 'E_OPERATION_DENIED')
    snapshot = deepcopy(envelope)
    return guarded(current_registry, request, snapshot['binding'], lambda: writer(snapshot))

def reuse_public(current_registry, request, reference):
    validate(reference, 'public_reference')
    require(request['operation'] == 'knowledge.reuse', 'E_OPERATION_DENIED')
    authorize(current_registry(), request)
    require(request['goal_id'] in reference['applicable_goal_ids'], 'E_KNOWLEDGE_SCOPE')
    # Return only a public locator; never originating learner activity or goal lists.
    return {k: reference[k] for k in ('contract_version', 'provenance', 'artifact_sha256')}
