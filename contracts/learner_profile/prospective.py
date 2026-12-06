"""Opt-in A03 0.3.0 prospective longitudinal update; no runtime dispatch.

Historical local mode accepts an A06 Diagnostic only inside A06 custody.
Cross-agent A03 uses custody.Received and never receives a Diagnostic or keys.
"""
from copy import deepcopy
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from . import longitudinal
from ..assessment import diagnostic, prospective as membership
from ..learning_plan import plan
from ..curriculum import publication
from ..extraction.contract import require, encode, decode, sha

VERSION = '0.3.0'
SCHEMA = json.loads(Path(__file__).with_name('learner-profile-0.3.0.schema.json').read_text())
INSTRUCTIONS = Path(__file__).resolve().parents[2] / 'agents/a03-learning-analyst/skills/analyze-learner/PROSPECTIVE.md'
Draft202012Validator.check_schema(SCHEMA)


def validate(value, definition='profile'):
    Draft202012Validator({'$ref': '#/$defs/' + definition, '$defs': SCHEMA['$defs']}).validate(value)


def output_schema():
    def expand(node):
        if isinstance(node, list):
            return [expand(v) for v in node]
        if not isinstance(node, dict):
            return node
        if '$ref' in node:
            return expand(SCHEMA['$defs'][node['$ref'].split('/')[-1]])
        return {k: expand(v) for k, v in node.items()}
    return {'$schema': SCHEMA['$schema'], **expand(SCHEMA['$defs']['analysis'])}


def calculate(selected, result):
    """Arithmetic only: callers must first verify frozen membership and A06 grades."""
    metric = selected['metric']
    rows = {r['item_id']: r for r in result['items']}
    numerator = 0
    for member in selected['members']:
        row = rows[member['item_id']]
        require(row['objective_id'] == metric['objective_id'], 'E_ANALYST_OBJECTIVE')
        if row['status'] == 'answered':
            require(member['criterion_id'] in row['judgments'], 'E_ANALYST_JUDGMENT')
            numerator += int(row['judgments'][member['criterion_id']]['met'])
    ratio = Fraction(numerator, selected['denominator'])
    threshold = Fraction(Decimal(str(metric['threshold'])))
    reached = {'>=': ratio >= threshold, '>': ratio > threshold, '==': ratio == threshold,
               '<=': ratio <= threshold, '<': ratio < threshold}[metric['comparison_operator']]
    numerical = dict(definition=metric, numerator=numerator, denominator=selected['denominator'],
                     value=float(ratio), threshold_reached=reached)
    return numerical


def verify(d, handoff, frozen, procedural_reference):
    """Revalidate complete existing A06/A04 chains, without semantic execution."""
    from ..assessment.custody import Received
    if isinstance(d, Received):
        return d.verify_received(handoff, frozen, procedural_reference)
    require(d.version in diagnostic.PROSPECTIVE_VERSIONS, 'E_ANALYST_VERSION')
    diagnostic.validate(handoff, 'handoff', d.version)
    require(handoff['binding'] == d.assignment['binding'], 'E_ANALYST_OWNER')

    def read(reference):
        data = d.guard('context.read', lambda: publication.read_published(d.root, reference['artifact_path']))
        require(sha(data) == reference['artifact_sha256'], 'E_ANALYST_DIGEST')
        return decode(data, publication.MAX_BYTES)

    # Require both published artifacts before idempotent A06 recovery: never create
    # a missing assessment result/evidence as a side effect of analysis.
    result = read(handoff['result'])
    evidence = read(handoff['competency_evidence'])
    diagnostic.validate(result, 'result', d.version)
    diagnostic.validate(evidence, 'competency-evidence', d.version)
    require(evidence['result'] == handoff['result'] and evidence['observations'] == result['items'], 'E_ANALYST_EVIDENCE')
    def missing(*_):
        require(False, 'E_ANALYST_MISSING_PUBLICATION')
    require(d.complete(missing, result['responses']['artifact_sha256']) == handoff, 'E_ANALYST_ASSESSMENT')
    # Recovery must also reproduce the exact existing competency evidence bytes.
    require(read(handoff['competency_evidence']) == evidence, 'E_ANALYST_EVIDENCE')
    require(membership.verify(d) == frozen, 'E_ANALYST_MEMBERSHIP')
    record = membership.verified_plan(d)
    if record['contract_version'] == '0.3.0':
        from ..learning_plan import continuous
        return interpret(read, handoff, frozen, procedural_reference, record,
                         continuous.validate, continuous.profile_schema)
    return interpret(read, handoff, frozen, procedural_reference, record)


def interpret(read, handoff, frozen, procedural_reference, record, plan_validator=None, prior_validator=None):
    """Downstream validation of authorized public evidence; no Diagnostic or keys."""
    version = handoff['contract_version']
    diagnostic.validate(handoff, 'handoff', version)
    membership.validate(frozen, 'receipt')
    selected = read(frozen['membership'])
    membership.validate(selected)
    require(frozen['binding'] == selected['binding'] == handoff['binding'], 'E_ANALYST_OWNER')
    require(all(frozen[k] == selected[k] for k in ('assessment', 'rubric', 'plan', 'denominator')), 'E_ANALYST_MEMBERSHIP')
    require(record == read(selected['plan']), 'E_ANALYST_PLAN')
    from ..learning_plan import adaptive
    (plan_validator or adaptive.validate)(record)
    require(record['binding'] == handoff['binding'], 'E_ANALYST_OWNER')
    result = read(handoff['result'])
    evidence = read(handoff['competency_evidence'])
    for value, definition in ((result, 'result'), (evidence, 'competency-evidence')):
        diagnostic.validate(value, definition, version)
        require(value['binding'] == handoff['binding'] and value['assignment_id'] == handoff['assignment_id'], 'E_ANALYST_OWNER')
    require(evidence['result'] == handoff['result'] and evidence['observations'] == result['items'] and evidence['evidence_status'] == result['evidence_status'], 'E_ANALYST_EVIDENCE')
    require(selected['assessment'] == result['assessment'] and selected['rubric'] == result['keyset'] and selected['assignment'] == result['assignment'], 'E_ANALYST_EXACT_REFERENCE')
    binding = handoff['binding']
    prefix = f"artifacts/assessment/{version}/{binding['learner_id']}/{binding['goal_id']}/{handoff['assignment_id']}/"
    refs = {**{k:result[k] for k in ('assignment','assessment','responses')},
            'answer-key':result['keyset'], 'result':handoff['result'],
            'competency-evidence':handoff['competency_evidence'], 'prospective-membership':frozen['membership']}
    require(all(ref['artifact_path'] == prefix+stage+'.json' for stage,ref in refs.items()), 'E_ANALYST_EXACT_REFERENCE')
    assignment = read(result['assignment'])
    assessment = read(result['assessment'])
    responses = read(result['responses'])
    for value, definition in ((assignment,'assignment'), (assessment,'assessment'), (responses,'responses')):
        diagnostic.validate(value, definition, version)
        require(value['binding'] == handoff['binding'] and value['assignment_id'] == handoff['assignment_id'], 'E_ANALYST_OWNER')
    require(assignment['prospective']['plan'] == selected['plan'] and assignment['prospective']['authorization_id'] == selected['authorization_id'], 'E_ANALYST_SCOPE')
    require(assessment['keyset_sha256'] == selected['rubric']['artifact_sha256'] and responses['assessment_sha256'] == result['assessment']['artifact_sha256'], 'E_ANALYST_EXACT_REFERENCE')
    require(evidence['curriculum'] == assignment['curriculum'] == record['curriculum'], 'E_ANALYST_CURRICULUM')
    require(selected['objective_id'] == selected['metric']['objective_id'] and selected['construct'] == selected['metric']['construct'], 'E_ANALYST_METRIC')
    pairs = [(r['item_id'],r['criterion_id']) for r in selected['members']]
    decisions = [(r['item_id'],r['criterion_id']) for r in selected['decisions']]
    require(len(decisions) == len(set(decisions)) and all(not r['included'] or (r['unambiguous'] and r['construct_matches']) for r in selected['decisions']), 'E_ANALYST_MEMBERSHIP')
    included = sorted((r['item_id'],r['criterion_id']) for r in selected['decisions'] if r['included'])
    require(len(pairs) == len(set(pairs)) == selected['denominator'] > 0 and pairs == included, 'E_ANALYST_MEMBERSHIP')
    require([r['item_id'] for r in result['items']] == [r['item_id'] for r in assessment['items']], 'E_ANALYST_ITEMS')
    for row in result['items']:
        answered = row['item_id'] in responses['answers']
        require(row['status'] == ('answered' if answered else 'missing'), 'E_ANALYST_RESPONSE')
        if answered:
            require(len(row['judgments']) == row['possible'], 'E_ANALYST_SCORE')
            for judgment in row['judgments'].values():
                require(judgment['quote'] in responses['answers'][row['item_id']] and (not judgment['met'] or bool(judgment['quote'].strip())), 'E_ANALYST_QUOTE')
        require(row['earned'] == sum(int(j['met']) for j in row['judgments'].values()), 'E_ANALYST_SCORE')
        require(answered or (not row['judgments'] and row['earned'] == 0), 'E_ANALYST_SCORE')
    require(result['earned'] == sum(r['earned'] for r in result['items']) and result['possible'] == sum(r['possible'] for r in result['items']) and result['percentage'] == round(100*result['earned']/result['possible'], 2), 'E_ANALYST_SCORE')
    previous = read(record['source']['profile'])
    (prior_validator or longitudinal.validate)(previous)
    require(previous['binding'] == handoff['binding'], 'E_ANALYST_OWNER')
    sources = dict(plan=selected['plan'], membership=frozen['membership'],
                   result=handoff['result'], competency_evidence=handoff['competency_evidence'],
                   procedural_evidence=procedural_reference)
    metric = deepcopy(selected['metric'])
    require(metric == record['adaptation']['experiment']['metric'], 'E_ANALYST_METRIC')
    numerical = calculate(selected, result)
    procedural = None
    unmet = list(SCHEMA['$defs']['procedural_evidence']['properties']['checks']['properties'])
    resolved = {}
    if procedural_reference is not None:
        procedural = read(procedural_reference)
        validate(procedural, 'procedural_evidence')
        require(procedural['binding'] == handoff['binding'], 'E_ANALYST_OWNER')
        require(procedural['references'] == {k: sources[k] for k in procedural['references']}, 'E_ANALYST_PROCEDURE_BINDING')
        unmet = []
        for name, check in procedural['checks'].items():
            for reference in check['evidence']:
                artifact = read(reference)
                require(not isinstance(artifact, dict) or artifact.get('binding', handoff['binding']) == handoff['binding'], 'E_ANALYST_OWNER')
                resolved[reference['artifact_path']] = artifact
            if check['status'] != 'verified' or not check['evidence']:
                unmet.append(name)
    experiment = dict(status='unevaluable' if unmet else 'procedurally-evaluable',
                      unmet_requirements=unmet, validity='not-established',
                      causal_effect='not-established', learning_effectiveness='not-established')
    context = dict(previous=previous, plan=record, membership=selected, result=result,
                   competency_evidence=evidence, procedural_evidence=procedural, metric=numerical)
    # Resolve public transitive artifact references for an isolated native turn.
    # A06 custodial key references remain explicitly opaque, never semantic input.
    seen = set()
    def resolve(value):
        if isinstance(value, list):
            for row in value:
                resolve(row)
        elif isinstance(value, dict):
            if 'artifact_path' in value and 'artifact_sha256' in value:
                path = value['artifact_path']
                if Path(path).name in ('answer-key.json', 'keyset.json'):
                    return
                identity = (path, value['artifact_sha256'])
                if identity not in seen:
                    seen.add(identity)
                    artifact = read(value)
                    require(path not in resolved or resolved[path] == artifact, 'E_ANALYST_REFERENCE_CONFLICT')
                    resolved[path] = artifact
                    resolve(artifact)
            else:
                for key, row in value.items():
                    if key not in ('keyset', 'rubric'):
                        resolve(row)
    resolve(context)
    return sources, record['source']['profile'], context, experiment, resolved


def complete(d, handoff, frozen, procedural_reference, analyze):
    """One native callback receives a complete packet; recovery invokes none."""
    handoff, frozen, procedural_reference = deepcopy((handoff, frozen, procedural_reference))
    verified = verify(d, handoff, frozen, procedural_reference)
    sources, previous, context, experiment, resolved = verified
    version = getattr(d, 'profile_version', VERSION)
    base = dict(contract_version=version, agent_id='A03', binding=handoff['binding'],
                sources=sources, previous=previous, metric=context['metric'], experiment=experiment)
    if version != VERSION:
        base['custody'] = deepcopy(d.provenance)
    path = f'artifacts/learner-profile/{version}/{sha(encode(base))}.json'

    def check(record):
        (d.validate_profile(record) if version != VERSION else validate(record))
        require(all(record[k] == v for k, v in base.items()), 'E_ANALYST_BINDING')
        analysis = record['analysis']
        if experiment['status'] == 'unevaluable':
            require(analysis['hypothesis_disposition'] == 'inconclusive', 'E_ANALYST_UNEVALUABLE')
        for category, claims in analysis.items():
            if category == 'hypothesis_disposition':
                continue
            for claim in claims:
                for support in claim['support']:
                    plan.pointer(context[support['artifact']], support['pointer'])
        return record

    try:
        record = check(decode(d.guard('context.read', lambda: publication.read_published(d.root, path)), publication.MAX_BYTES))
    except FileNotFoundError:
        packet = dict(stage='prospective-analysis', instructions=INSTRUCTIONS.read_text(),
                      data=deepcopy(context), experiment=deepcopy(experiment),
                      resolved_references=deepcopy(resolved), output_schema=output_schema())
        if version != VERSION:
            packet['custody'] = deepcopy(d.provenance)
        analysis = d.guard('learner.process', lambda: analyze(packet))
        record = check({**base, 'analysis': analysis})
    require(verify(d, handoff, frozen, procedural_reference) == verified, 'E_ANALYST_CONTEXT_CHANGED')
    receipt = d.guard('artifact.persist', lambda: publication.persist(d.root, path, encode(record)))
    result = dict(contract_version=version, agent_id='A03', event='LearnerProfileUpdated',
                  binding=handoff['binding'], profile={k: receipt[k] for k in ('artifact_path','artifact_sha256')},
                  previous=previous, adaptation='A04-decision-required')
    if version != VERSION:
        result['custody'] = deepcopy(d.provenance)
        d.validate_profile(result, 'handoff')
    else:
        validate(result, 'handoff')
    return result
