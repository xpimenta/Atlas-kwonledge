"""Self-contained A06 0.5.0 handoffs; no dispatch, retries or evidence retrieval."""
from copy import deepcopy
from pathlib import Path
from jsonschema import Draft202012Validator
from . import diagnostic, prospective
from ..extraction.contract import require, encode, sha

INSTRUCTIONS = Path(__file__).resolve().parents[2] / 'agents/a06-independent-assessor/skills/diagnose-competency'
FIELDS = {
    'generation': {'assignment', 'assignment_sha256', 'knowledge', 'curriculum'},
    'selection': {'rubric', 'rules'},
    'grading': {'keyset', 'responses', 'keyset_sha256', 'responses_sha256'},
}
FILES = {'generation': 'GENERATE', 'selection': 'SELECT', 'grading': 'GRADE'}


def output_schema(stage):
    """Project only the authoritative output definition and its reachable refs."""
    require(stage in FIELDS, 'E_SEMANTIC_STAGE')
    if stage == 'selection':
        schema = prospective.SCHEMA['$defs']['membership']['properties']['decisions']
        resolver = diagnostic.REGISTRY.resolver(prospective.SCHEMA['$id'])
    else:
        definition = 'keyset' if stage == 'generation' else 'grading'
        schema = diagnostic.SCHEMAS['0.5.0']['$defs'][definition]
        resolver = diagnostic.REGISTRY.resolver(diagnostic.SCHEMAS['0.5.0']['$id'])

    def expand(node, scope):
        if isinstance(node, list):
            return [expand(value, scope) for value in node]
        if not isinstance(node, dict):
            return node
        if '$ref' in node:
            resolved = scope.lookup(node['$ref'])
            target = expand(resolved.contents, resolved.resolver)
            siblings = {key: expand(value, scope) for key, value in node.items() if key != '$ref'}
            return {'allOf': [target, siblings]} if siblings else target
        return {key: expand(value, scope) for key, value in node.items()}

    result = {'$schema': 'https://json-schema.org/draft/2020-12/schema', **expand(schema, resolver)}
    Draft202012Validator.check_schema(result)
    return result


def packet(stage, data):
    require(stage in FIELDS and set(data) == FIELDS[stage], 'E_SEMANTIC_INPUT')
    result = dict(stage=stage, instructions=(INSTRUCTIONS / (FILES[stage] + '-0.5.0.md')).read_text(),
                  data=deepcopy(data), output_schema=output_schema(stage))
    check(result)
    return result


def check(value):
    """Fail closed immediately before dispatch; compare against current sources."""
    require(set(value) == {'stage', 'instructions', 'data', 'output_schema'}, 'E_SEMANTIC_PACKET')
    stage = value['stage']
    require(stage in FIELDS and set(value['data']) == FIELDS[stage], 'E_SEMANTIC_INPUT')
    require(value['instructions'] == (INSTRUCTIONS / (FILES[stage] + '-0.5.0.md')).read_text(),
            'E_SEMANTIC_INSTRUCTIONS')
    require(value['output_schema'] == output_schema(stage), 'E_SEMANTIC_OUTPUT_CONTRACT')
    data = value['data']
    require(all(data.values()), 'E_SEMANTIC_INPUT')
    if stage == 'generation':
        diagnostic.validate(data['assignment'], 'assignment', '0.5.0')
        require(sha(encode(data['assignment'])) == data['assignment_sha256'], 'E_ASSIGNMENT_DIGEST')
    elif stage == 'selection':
        diagnostic.validate(data['rubric'], 'keyset', '0.5.0')
        require(set(data['rules']) == {'objective_id', 'construct', 'inclusion_rules', 'exclusion_rules'},
                'E_SEMANTIC_INPUT')
    else:
        diagnostic.validate(data['keyset'], 'keyset', '0.5.0')
        diagnostic.validate(data['responses'], 'responses', '0.5.0')
        require(sha(encode(data['keyset'])) == data['keyset_sha256'], 'E_KEYSET_DIGEST')
        require(sha(encode(data['responses'])) == data['responses_sha256'], 'E_RESPONSE_DIGEST')
    return value
