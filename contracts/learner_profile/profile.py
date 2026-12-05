"""A03 thin native semantic boundary. Trusted caller supplies exact A06 descriptor."""
from copy import deepcopy
from pathlib import Path
import json
from jsonschema import Draft202012Validator
from ..assessment import diagnostic
from ..identity import authorization
from ..curriculum import publication
from ..extraction.contract import require, encode, decode, sha

VERSION = '0.1.0'
SCHEMA = json.loads(Path(__file__).with_name('learner-profile-0.1.0.schema.json').read_text())
Draft202012Validator.check_schema(SCHEMA)

def validate_schema(value, definition='profile'):
    Draft202012Validator({'$ref': '#/$defs/' + definition, '$defs': SCHEMA['$defs']}, registry=diagnostic.REGISTRY).validate(value)

CATEGORIES = ('observed_performance', 'strengths', 'gaps_and_misconceptions',
              'provisional_hypotheses', 'limitations', 'unknown_characteristics', 'evidence_required')


def verify_assessment(root, registry, principal, handoff):
    diagnostic.validate(handoff, 'handoff', '0.3.0')
    source = deepcopy(handoff)
    binding = source['binding']

    def guard(operation, effect):
        return authorization.guarded(registry, {**binding, 'principal_id': principal,
                                                'operation': operation}, binding, effect)

    def read(reference, definition):
        data = guard('context.read', lambda: publication.read_published(root, reference['artifact_path']))
        require(sha(data) == reference['artifact_sha256'], 'E_PROFILE_DIGEST')
        value = decode(data, publication.MAX_BYTES)
        diagnostic.validate(value, definition, '0.3.0')
        require(value['binding'] == binding and value['assignment_id'] == source['assignment_id'], 'E_PROFILE_OWNER')
        return value

    result = read(source['result'], 'result')
    evidence = read(source['competency_evidence'], 'competency-evidence')
    require(evidence['result'] == source['result'], 'E_PROFILE_RESULT')
    require(evidence['observations'] == result['items'], 'E_PROFILE_OBSERVATIONS')
    require(evidence['evidence_status'] == result['evidence_status'], 'E_PROFILE_PROVENANCE')
    return source, result, evidence, guard


def complete(root, registry, principal, handoff, analyze):
    source, result, evidence, guard = verify_assessment(root, registry, principal, handoff)
    binding = source["binding"]
    key = sha(encode(source))
    path = f"artifacts/learner-profile/{VERSION}/{key}.json"
    base = dict(contract_version=VERSION, agent_id='A03', binding=binding,
                source=source, evidence_status=result['evidence_status'],
                original_result=result, original_evidence=evidence)

    def validate(record):
        validate_schema(record)
        require(set(record) == set(base) | {'analysis'}, 'E_PROFILE_FIELDS')
        require(all(record[k] == v for k, v in base.items()), 'E_PROFILE_BINDING')
        analysis = record['analysis']
        require(set(analysis) == set(CATEGORIES), 'E_PROFILE_CATEGORIES')
        for category, rows in analysis.items():
            require(isinstance(rows, list) and bool(rows), 'E_PROFILE_EMPTY')
            for row in rows:
                require(set(row) == {'text', 'support'}, 'E_PROFILE_CLAIM')
                require(isinstance(row['text'], str) and bool(row['text'].strip()), 'E_PROFILE_TEXT')
                require(isinstance(row['support'], list) and bool(row['support']), 'E_PROFILE_SUPPORT')
                for support in row['support']:
                    require(set(support) == {'artifact', 'pointer'}, 'E_PROFILE_SUPPORT')
                    require(support['artifact'] in ('result', 'competency_evidence'), 'E_PROFILE_SUPPORT')
                    value = result if support['artifact'] == 'result' else evidence
                    pointer = support['pointer']
                    require(isinstance(pointer, str) and pointer.startswith('/'), 'E_PROFILE_POINTER')
                    try:
                        for token in pointer[1:].split('/'):
                            token = token.replace('~1', '/').replace('~0', '~')
                            if isinstance(value, list):
                                require(token.isdigit() and str(int(token)) == token, 'E_PROFILE_POINTER')
                                value = value[int(token)]
                            else:
                                value = value[token]
                    except (KeyError, IndexError, TypeError, ValueError):
                        require(False, 'E_PROFILE_POINTER')
        return record

    try:
        record = decode(guard('context.read', lambda: publication.read_published(root, path)), publication.MAX_BYTES)
        validate(record)
    except FileNotFoundError:
        analysis = guard('learner.process', lambda: analyze(deepcopy(result), deepcopy(evidence)))
        record = validate({**base, 'analysis': analysis})
    receipt = guard('artifact.persist', lambda: publication.persist(root, path, encode(record)))
    handoff = dict(contract_version=VERSION, agent_id='A03', event='LearnerProfileUpdated',
                binding=binding, profile={k: receipt[k] for k in ('artifact_path', 'artifact_sha256')})
    validate_schema(handoff, 'handoff')
    return handoff
