"""A04 native semantic boundary; trusted caller supplies authorization, not the model."""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from ..learner_profile import profile
from ..assessment import diagnostic
from ..curriculum import multi_unit, publication
from ..identity import authorization
from ..extraction.contract import require, encode, decode, sha

VERSION = '0.1.0'
SCHEMA = json.loads(Path(__file__).with_name('learning-plan-0.1.0.schema.json').read_text())
Draft202012Validator.check_schema(SCHEMA)


def validate(value, definition='plan'):
    Draft202012Validator({'$ref': '#/$defs/' + definition, '$defs': SCHEMA['$defs']}).validate(value)


def pointer(value, path):
    require(path.startswith('/') and path != '/', 'E_PLAN_POINTER')
    try:
        for token in path[1:].split('/'):
            require('~' not in token.replace('~0', '').replace('~1', ''), 'E_PLAN_POINTER')
            token = token.replace('~1', '/').replace('~0', '~')
            if isinstance(value, list):
                require(token.isdigit() and str(int(token)) == token, 'E_PLAN_POINTER')
                value = value[int(token)]
            else:
                value = value[token]
    except (KeyError, IndexError, TypeError, ValueError):
        require(False, 'E_PLAN_POINTER')
    require(value is not None and value != [] and value != '', 'E_PLAN_EMPTY_SUPPORT')
    return value


def complete(root, registry, principal, handoff, curriculum_reference, curriculum_authorization,
             inputs, budget, plan):
    """One synchronous native callback; no keys, provider SDK, scheduler or tutor.

    inputs are original A02 review inputs. budget is explicit trusted task state.
    Publication recovery revalidates current authorization and all upstream inputs.
    """
    profile.validate_schema(handoff, 'handoff')
    validate(budget, 'budget')
    source, budget = deepcopy(handoff), deepcopy(budget)
    curriculum_reference = deepcopy(curriculum_reference)
    validate(curriculum_reference, 'reference')
    binding = source['binding']
    require(budget['binding'] == binding == curriculum_authorization['binding'], 'E_PLAN_OWNER')
    runner = multi_unit.Curriculum(root, registry, principal, curriculum_authorization, inputs)

    def guard(operation, effect):
        request = {**binding, 'principal_id': principal, 'operation': operation}
        multi_unit.authorize_reuse(registry, request, runner.authorization['units'])
        return authorization.guarded(registry, request, binding, effect)

    def read(reference):
        data = guard('context.read', lambda: publication.read_published(root, reference['artifact_path']))
        require(sha(data) == reference['artifact_sha256'], 'E_PLAN_DIGEST')
        return decode(data, publication.MAX_BYTES)

    def context():
        record = read(source['profile'])
        profile.validate_schema(record)
        require(record['binding'] == binding, 'E_PLAN_OWNER')
        # Reuse A03's complete validation of its preserved result/evidence and pointers;
        # an existing verified profile must be recovered without semantic analysis.
        def unexpected(*_):
            require(False, 'E_PLAN_PROFILE_MISSING')
        recovered = profile.complete(root, registry, principal, record['source'], unexpected)
        require(recovered == source, 'E_PLAN_PROFILE_BINDING')
        receipt, curriculum = runner.verify_record(curriculum_reference['artifact_sha256'])
        require(curriculum_reference == {k: receipt[k] for k in ('artifact_path', 'artifact_sha256')}, 'E_PLAN_CURRICULUM')
        evidence = record['original_evidence']
        require(evidence['curriculum'] == curriculum_reference, 'E_PLAN_CURRICULUM')
        require(evidence['curriculum_context']['assessments'] == curriculum['assessments'], 'E_PLAN_PROVENANCE')
        require(evidence['curriculum_context']['unresolved_contradictions'] == curriculum['unresolved_contradictions'], 'E_PLAN_PROVENANCE')
        expected_units = [{'reference': {k:u['reference'][k] for k in ('artifact_path','artifact_sha256')},
                           'raw_coverage_gaps':u['validated_knowledge']['raw_coverage_gaps'],
                           'limitations':u['validated_knowledge']['raw_candidate']['limitations'],
                           'apparent_contradictions':u['apparent_contradictions']} for u in curriculum['units']]
        require(evidence['curriculum_context']['units'] == expected_units, 'E_PLAN_PROVENANCE')
        return record, curriculum

    learner, curriculum = context()
    base = dict(contract_version=VERSION, agent_id='A04', binding=binding, source=source,
                curriculum=curriculum_reference, budget=budget, evidence_status=learner['evidence_status'], coverage='partial')
    path = f"artifacts/learning-plan/{VERSION}/{sha(encode(base))}.json"

    def check(record):
        validate(record)
        require(all(record[k] == v for k,v in base.items()), 'E_PLAN_BINDING')
        draft = record['draft']
        objectives = draft['objectives']
        ids = [o['objective_id'] for o in objectives]
        require(len(set(ids)) == len(ids), 'E_PLAN_OBJECTIVES')
        require([o['priority'] for o in objectives] == list(range(1, len(ids)+1)), 'E_PLAN_PRIORITY')
        references = {u['reference']['artifact_sha256']: {k:u['reference'][k] for k in ('artifact_path','artifact_sha256')} for u in curriculum['units']}
        for objective in objectives:
            oid = objective['objective_id']
            require(oid in curriculum['assessments'], 'E_PLAN_OBJECTIVE')
            assessment = curriculum['assessments'][oid]
            require(assessment['contribution'] is not None and assessment['supporting_units'], 'E_PLAN_UNCOVERED')
            for reference in objective['knowledge']:
                require(reference['artifact_sha256'] in assessment['supporting_units'] and references.get(reference['artifact_sha256']) == reference, 'E_PLAN_KNOWLEDGE')
        activities = draft['session']['activities']
        require(set(a['objective_id'] for a in activities) == set(ids), 'E_PLAN_ACTIVITIES')
        for activity in activities:
            objective = next(o for o in objectives if o['objective_id'] == activity['objective_id'])
            require(all(r in objective['knowledge'] for r in activity['knowledge']), 'E_PLAN_KNOWLEDGE')
        require(sum(a['minutes'] for a in activities) == draft['session']['minutes'] <= budget['minutes'], 'E_PLAN_TIME')
        decisions = [o['rationale'] for o in objectives] + [draft['method']['choice'], draft['experiment']['hypothesis']] + draft['remaining_gaps']
        for decision in decisions:
            require({s['artifact'] for s in decision['support']} == {'profile','curriculum'}, 'E_PLAN_EVIDENCE_PAIR')
            for support in decision['support']:
                require(support['pointer'].startswith('/analysis/') if support['artifact'] == 'profile' else support['pointer'].startswith('/assessments/'), 'E_PLAN_EVIDENCE_SCOPE')
                pointer(learner if support['artifact'] == 'profile' else curriculum, support['pointer'])
        for objective in objectives:
            require(any(s['artifact'] == 'curriculum' and s['pointer'] == '/assessments/' + objective['objective_id'].replace('~','~0').replace('/','~1') for s in objective['rationale']['support']), 'E_PLAN_OBJECTIVE_EVIDENCE')
        return record

    try:
        record = check(decode(guard('context.read', lambda: publication.read_published(root, path)), publication.MAX_BYTES))
    except FileNotFoundError:
        draft = guard('learner.process', lambda: plan(deepcopy(learner), deepcopy(curriculum), deepcopy(budget)))
        record = check({**base, 'draft': draft})
    require(context() == (learner, curriculum), 'E_PLAN_CONTEXT_CHANGED')
    receipt = guard('artifact.persist', lambda: publication.persist(root, path, encode(record)))
    result = dict(contract_version=VERSION, agent_id='A04', event='LearningPlanUpdated', binding=binding,
                  plan={k:receipt[k] for k in ('artifact_path','artifact_sha256')}, teaching_context=deepcopy(record['draft']))
    validate(result, 'handoff')
    return result
