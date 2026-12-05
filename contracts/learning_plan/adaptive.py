"""A04 bounded adaptation: one native planning callback, immutable recovery.

Trusted caller authenticates authority and A03 descriptors. No downstream execution.
"""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from . import plan
from ..learner_profile import longitudinal
from ..curriculum import multi_unit, publication
from ..identity import authorization
from ..extraction.contract import require, encode, decode, sha

VERSION = '0.2.0'
SCHEMA = json.loads(Path(__file__).with_name('learning-plan-0.2.0.schema.json').read_text())
Draft202012Validator.check_schema(SCHEMA)


def validate(value, definition='adaptive_plan'):
    Draft202012Validator({'$ref':'#/$defs/'+definition, '$defs':SCHEMA['$defs']}).validate(value)


def complete(root, registry, principal, source, previous, verification, authority, planning):
    source, previous, verification, authority = deepcopy((source, previous, verification, authority))
    longitudinal.validate(source, 'handoff')
    plan.validate(previous, 'handoff')
    validate(authority, 'authority')
    binding = source['binding']
    require(binding == previous['binding'] == authority['binding'], 'E_ADAPT_OWNER')
    runner = multi_unit.Curriculum(root, registry, principal, verification['a02_authorization'], verification['inputs'])

    def guard(operation, effect):
        request = {**binding, 'principal_id':principal, 'operation':operation}
        multi_unit.authorize_reuse(registry, request, runner.authorization['units'])
        return authorization.guarded(registry, request, binding, effect)

    def read(reference):
        data = guard('context.read', lambda:publication.read_published(root, reference['artifact_path']))
        require(sha(data) == reference['artifact_sha256'], 'E_ADAPT_DIGEST')
        return decode(data, publication.MAX_BYTES)

    def missing(*_):
        require(False, 'E_ADAPT_UPSTREAM_MISSING')

    def context():
        learner = read(source['profile'])
        longitudinal.validate(learner)
        require(longitudinal.complete(root, registry, principal, learner['sources'], verification, missing) == source, 'E_ADAPT_PROFILE')
        require(learner['sources']['plan'] == previous and source['previous'] == learner['sources']['previous'], 'E_ADAPT_PREDECESSOR')
        receipt, curriculum = runner.verify_record(verification['curriculum']['artifact_sha256'])
        require(verification['curriculum'] == {k:receipt[k] for k in ('artifact_path','artifact_sha256')}, 'E_ADAPT_CURRICULUM')
        require(binding == runner.authorization['binding'], 'E_ADAPT_OWNER')
        return dict(profile=learner, previous=read(previous['plan']), curriculum=curriculum)

    evidence = context()
    base = dict(contract_version=VERSION, agent_id='A04', binding=binding, source=source,
                previous=previous['plan'], curriculum=verification['curriculum'], authority=authority,
                previous_experiment=deepcopy(evidence['profile']['experiment']),
                limitations=SCHEMA['$defs']['adaptive_plan']['properties']['limitations']['const'])
    path = f'artifacts/learning-plan/{VERSION}/{sha(encode(base))}.json'

    def check(record):
        validate(record)
        require(all(record[k] == v for k,v in base.items()), 'E_ADAPT_BINDING')
        draft = record['adaptation']
        require(draft['decision'] in authority['allowed_decisions'], 'E_ADAPT_AUTHORITY')
        elements = draft['strategy_elements']
        for element in elements:
            require(element['previous_pointer'].startswith('/draft/'), 'E_ADAPT_ELEMENT')
            plan.pointer(evidence['previous'], element['previous_pointer'])
        require(draft['decision'] not in ('maintain','defer') or all(e['action']=='preserve' for e in elements), 'E_ADAPT_MAINTAIN')
        require(draft['decision'] not in ('adjust','replace') or any(e['action']=='change' for e in elements), 'E_ADAPT_CHANGE')
        priorities = draft['priorities']
        ids = [p['objective_id'] for p in priorities]
        require(len(set(ids)) == len(ids) and [p['priority'] for p in priorities] == list(range(1,len(ids)+1)), 'E_ADAPT_PRIORITIES')
        scope = verification['a02_authorization']['objectives']
        units = {u['reference']['artifact_sha256']:{k:u['reference'][k] for k in ('artifact_path','artifact_sha256')} for u in evidence['curriculum']['units']}
        for p in priorities:
            oid = p['objective_id']
            require(oid in scope and oid in evidence['curriculum']['assessments'], 'E_ADAPT_SCOPE')
            a = evidence['curriculum']['assessments'][oid]
            require(a['contribution'] is not None and a['supporting_units'], 'E_ADAPT_UNCOVERED')
            require(all(units.get(r['artifact_sha256']) == r and r['artifact_sha256'] in a['supporting_units'] for r in p['knowledge']), 'E_ADAPT_KNOWLEDGE')
        require(draft['experiment']['metric']['objective_id'] in ids, 'E_ADAPT_METRIC_SCOPE')
        intervention = draft['intervention']
        require(draft['decision'] != 'defer' or intervention is None, 'E_ADAPT_DEFER')
        if intervention is not None:
            require(authority['intervention_allowed'], 'E_ADAPT_INTERVENTION_AUTHORITY')
            require(sum(a['minutes'] for a in intervention['activities']) == intervention['minutes'] <= authority['minutes'], 'E_ADAPT_TIME')
            for a in intervention['activities']:
                require(a['objective_id'] in ids, 'E_ADAPT_SCOPE')
                p = next(p for p in priorities if p['objective_id']==a['objective_id'])
                require(all(r in p['knowledge'] for r in a['knowledge']), 'E_ADAPT_KNOWLEDGE')
        claims = [draft['rationale'], draft['experiment']['hypothesis']] + draft['uncertainties'] + draft['evidence_requirements'] + [p['rationale'] for p in priorities] + [e['rationale'] for e in elements]
        for claim in claims:
            for support in claim['support']:
                plan.pointer(evidence[support['artifact']], support['pointer'])
        require(any(s['artifact']=='profile' for s in draft['rationale']['support']), 'E_ADAPT_LONGITUDINAL_SUPPORT')
        return record

    try:
        record = check(decode(guard('context.read', lambda:publication.read_published(root,path)),publication.MAX_BYTES))
    except FileNotFoundError:
        draft = guard('learner.process', lambda:planning(deepcopy(evidence),deepcopy(authority)))
        record = check({**base,'adaptation':draft})
    require(context() == evidence, 'E_ADAPT_CONTEXT_CHANGED')
    receipt = guard('artifact.persist', lambda:publication.persist(root,path,encode(record)))
    result = dict(contract_version=VERSION,agent_id='A04',event='LearningPlanUpdated',binding=binding,
                  plan={k:receipt[k] for k in ('artifact_path','artifact_sha256')},previous=previous['plan'],
                  downstream='A05-0.1.0-and-A06-0.3.0-incompatible-execution-blocked')
    validate(result,'adaptive_handoff')
    return result
