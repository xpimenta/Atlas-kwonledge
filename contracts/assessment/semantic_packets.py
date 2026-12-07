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


def output_schema(stage, *, allow_insufficient=False):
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
    if allow_insufficient:
        require(stage == 'generation', 'E_SEMANTIC_STAGE')
        result = {'$schema': result.pop('$schema'), 'anyOf': [result, {'type': 'null'}]}
    Draft202012Validator.check_schema(result)
    return result


def input_fields(stage, data):
    if stage == 'generation' and 'coverage_requirements' in data:
        return FIELDS[stage] | {'coverage_requirements'}
    return FIELDS[stage]


def instructions(stage, data):
    filename = FILES[stage] + '-0.5.0.md'
    if stage == 'generation' and 'coverage_requirements' in data:
        return ((INSTRUCTIONS / filename).read_text() + '\n' +
                (INSTRUCTIONS / 'CONTINUOUS-COVERAGE.md').read_text())
    return (INSTRUCTIONS / filename).read_text()


def packet(stage, data):
    require(stage in FIELDS and set(data) == input_fields(stage, data), 'E_SEMANTIC_INPUT')
    result = dict(stage=stage, instructions=instructions(stage, data),
                  data=deepcopy(data), output_schema=output_schema(
                      stage, allow_insufficient='coverage_requirements' in data))
    check(result)
    return result


def check(value):
    """Fail closed immediately before dispatch; compare against current sources."""
    require(set(value) == {'stage', 'instructions', 'data', 'output_schema'}, 'E_SEMANTIC_PACKET')
    stage = value['stage']
    require(stage in FIELDS and set(value['data']) == input_fields(stage, value['data']), 'E_SEMANTIC_INPUT')
    require(value['instructions'] == instructions(stage, value['data']),
            'E_SEMANTIC_INSTRUCTIONS')
    require(value['output_schema'] == output_schema(
        stage, allow_insufficient='coverage_requirements' in value['data']), 'E_SEMANTIC_OUTPUT_CONTRACT')
    data = value['data']
    require(all(data.values()), 'E_SEMANTIC_INPUT')
    if stage == 'generation':
        if 'coverage_requirements' in data:
            rules = data['coverage_requirements']
            require(set(rules) == set(prospective.CONTENT_RULES), 'E_SEMANTIC_INPUT')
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


def execute(d, stage, response=None, *, responses_sha256=None):
    """Prepare or apply one 0.5.0 stage; existing publications recover without a turn."""
    from jsonschema import Draft202012Validator

    require(d.version == '0.5.0' and stage in FIELDS, 'E_SEMANTIC_STAGE')
    if stage == 'generation':
        data = d.generation_input()
        apply = d.freeze
    elif stage == 'selection':
        data = prospective.selection_input(d)
        apply = d.freeze_membership
    else:
        data = d.grading_input(responses_sha256)
        apply = lambda callback: d.complete(callback, responses_sha256)
    if set(data) != input_fields(stage, data):
        return data
    prepared = packet(stage, data)
    digest = sha(encode(prepared))
    if response is None:
        return dict(packet=prepared, packet_sha256=digest)
    require(set(response) == {'packet_sha256', 'output'} and
            response['packet_sha256'] == digest, 'E_SEMANTIC_PACKET_DIGEST')
    output = deepcopy(response['output'])
    if stage != 'generation' or output is not None:
        Draft202012Validator(prepared['output_schema']).validate(output)

    def consume(*inputs):
        if stage == 'generation':
            assignment, knowledge, curriculum = inputs
            current = dict(assignment=assignment, assignment_sha256=sha(encode(assignment)),
                           knowledge=knowledge, curriculum=curriculum)
            if d.continuous_delivery is not None:
                rules = prospective.content_rules(prospective.verified_plan(d))
                current['coverage_requirements'] = rules
                require(output is None or any(item['objective_id'] == rules['objective_id']
                                              for item in output['items']),
                        'E_INSUFFICIENT_CONSTRUCT_COVERAGE')
        elif stage == 'selection':
            rubric, rules = inputs
            current = dict(rubric=rubric, rules=rules)
        else:
            keys, responses = inputs
            current = dict(keyset=keys, responses=responses, keyset_sha256=sha(encode(keys)),
                           responses_sha256=sha(encode(responses)))
        require(sha(encode(packet(stage, current))) == digest, 'E_SEMANTIC_PACKET_DIGEST')
        return output

    return apply(consume)
