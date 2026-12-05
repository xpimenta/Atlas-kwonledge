"""A03 longitudinal boundary: one native interpretation, deterministic publication.

Caller authenticates descriptors, verification inputs and separate attestations.
No answer keys, grading, semantic retries, strategy selection or runtime engine.
"""
from copy import deepcopy
from datetime import datetime
import json
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from . import profile
from ..assessment import diagnostic
from ..learning_plan import plan
from ..tutoring import session
from ..curriculum import publication
from ..extraction.contract import require, encode, decode, sha

VERSION = '0.2.0'
SCHEMA = json.loads(Path(__file__).with_name('learner-profile-0.2.0.schema.json').read_text())
Draft202012Validator.check_schema(SCHEMA)


def validate(value, definition='profile'):
    Draft202012Validator({'$ref':'#/$defs/'+definition, '$defs':SCHEMA['$defs']},
                         format_checker=FormatChecker()).validate(value)


def complete(root, registry, principal, sources, verification, analyze):
    """verification contains existing Session constructor inputs and two A06 scopes.

    sources contains authenticated descriptors and references to separately authorized
    chronology/procedural evidence. Recovery rechecks inputs, never calls analyze.
    """
    sources, verification = deepcopy(sources), deepcopy(verification)
    validate(sources, 'sources')
    initial, before, evidence_before, guard = profile.verify_assessment(root, registry, principal, sources['initial'])
    subsequent, after, evidence_after, _ = profile.verify_assessment(root, registry, principal, sources['subsequent'])
    binding = initial['binding']
    require(all(sources[k]['binding'] == binding for k in ('previous','subsequent','plan','session')), 'E_LONG_OWNER')

    snapshots = {}

    def read(reference):
        data = guard('context.read', lambda:publication.read_published(root, reference['artifact_path']))
        require(sha(data) == reference['artifact_sha256'], 'E_LONG_DIGEST')
        value = decode(data, publication.MAX_BYTES)
        key = (reference['artifact_path'], reference['artifact_sha256'])
        require(key not in snapshots or snapshots[key] == value, 'E_LONG_CONTEXT_CHANGED')
        snapshots[key] = deepcopy(value)
        return value

    def missing(*_):
        require(False, 'E_LONG_PREDECESSOR_MISSING')

    previous = read(sources['previous']['profile'])
    profile.validate_schema(previous)
    require(previous['source'] == initial, 'E_LONG_PREDECESSOR')
    require(profile.complete(root, registry, principal, initial, missing) == sources['previous'], 'E_LONG_PREDECESSOR')
    runner = session.Session(root, registry, principal, sources['plan'], verification['curriculum'],
                             verification['a02_authorization'], verification['inputs'], verification['execution'])
    guard = runner.guard
    plan_record = read(sources['plan']['plan'])
    require(plan_record['source'] == sources['previous'], 'E_LONG_PLAN_PROFILE')
    report = read(sources['session']['report'])
    session.validate(report, 'report')
    require(report['binding'] == binding and report['record']['source'] == sources['plan'], 'E_LONG_SESSION_PLAN')
    require(runner.report(report['session'], report['remaining_gaps'], report['experiment_observations']) == sources['session'], 'E_LONG_SESSION_REPORT')
    require(sources['session']['status'] == report['record']['status'], 'E_LONG_SESSION_STATUS')
    require(initial != subsequent and before['assessment'] != after['assessment'], 'E_LONG_DISTINCT_ASSESSMENTS')
    assessors = []
    for key, result, evidence in [('initial',before,evidence_before),('subsequent',after,evidence_after)]:
        assignment = read(result['assignment'])
        diagnostic.validate(assignment, 'assignment', '0.3.0')
        scope = verification['assessment_scopes'][key]
        diagnostic.validate(scope, 'scope-authorization', '0.3.0')
        require(scope == {k:assignment[k] for k in scope}, 'E_LONG_SCOPE_AUTHORITY')
        require(assignment['binding'] == binding and assignment['assignment_id'] == sources[key]['assignment_id'], 'E_LONG_ASSIGNMENT')
        require(assignment['curriculum'] == verification['curriculum'] == evidence['curriculum'], 'E_LONG_CURRICULUM')
        require(assignment['competency'] == verification['assessment_scopes']['initial']['competency'], 'E_LONG_COMPETENCY')
        require(assignment['curriculum_authorization'] == verification['a02_authorization'], 'E_LONG_CURRICULUM_AUTHORITY')
        require(assignment['evidence_status'] == result['evidence_status'], 'E_LONG_EVIDENCE_STATUS')
        assessor = diagnostic.Diagnostic(root, registry, principal, assignment,
                                         lambda:verification['inputs'], assignment['evidence_status'], scope)
        assessors.append(assessor)
        assessor.context()  # Existing authorized A02 verification; does not open any key.
        for stage, definition in [('assignment','assignment'),('assessment','assessment'),('responses','responses'),('result','result'),('competency-evidence','competency-evidence')]:
            reference = (sources[key]['competency_evidence'] if stage == 'competency-evidence' else
                         sources[key]['result'] if stage == 'result' else result[stage])
            require(reference['artifact_path'] == assessor.path(stage), 'E_LONG_EXACT_REFERENCE')
            value = read(reference)
            diagnostic.validate(value, definition, '0.3.0')
            require(value['binding'] == binding and value['assignment_id'] == assignment['assignment_id'], 'E_LONG_ARTIFACT_OWNER')
        assessment = read(result['assessment'])
        responses = read(result['responses'])
        require(responses['assessment_sha256'] == result['assessment']['artifact_sha256'], 'E_LONG_RESPONSES')
        require(assessment['keyset_sha256'] == result['keyset']['artifact_sha256'] and
                result['keyset']['artifact_path'] == assessor.path('answer-key'), 'E_LONG_KEY_REFERENCE')
        for item, public_item in zip(result['items'], assessment['items']):
            require(item['item_id'] == public_item['item_id'] and item['objective_id'] in assignment['curriculum_authorization']['objectives'], 'E_LONG_ITEM_SCOPE')
    require(evidence_before['curriculum_context'] == evidence_after['curriculum_context'] == previous['original_evidence']['curriculum_context'], 'E_LONG_PROVENANCE')
    chronology, procedural = read(sources['chronology']), read(sources['procedural_evidence'])
    validate(chronology, 'chronology'); validate(procedural, 'procedural_evidence')
    require(chronology['binding'] == procedural['binding'] == binding, 'E_LONG_ATTESTATION_OWNER')
    stages = ['initial','previous','plan','session','subsequent']
    require([e['stage'] for e in chronology['events']] == stages, 'E_LONG_CHRONOLOGY')
    times = []
    for event in chronology['events']:
        require(event['descriptor_sha256'] == sha(encode(sources[event['stage']])), 'E_LONG_CHRONOLOGY_REFERENCE')
        times.append(datetime.fromisoformat(event['at'].replace('Z','+00:00')))
    require(all(a < b for a,b in zip(times,times[1:])), 'E_LONG_CHRONOLOGY_ORDER')
    # Differences are arithmetic on immutable grades, never a new grading decision.
    comparison = dict(initial_earned=before['earned'], initial_possible=before['possible'],
                      subsequent_earned=after['earned'], subsequent_possible=after['possible'],
                      earned_difference=after['earned']-before['earned'],
                      percentage_point_difference=after['percentage']-before['percentage'],
                      semantic_equivalence='not-implied')
    experiment = dict(status='unevaluable', reason='criterion-membership-not-unambiguously-defined', success=None)
    context = dict(previous=previous, initial_result=before, initial_evidence=evidence_before,
                   subsequent_result=after, subsequent_evidence=evidence_after, plan=plan_record,
                   session=report, chronology=chronology, procedural_evidence=procedural)
    base = dict(contract_version=VERSION, agent_id='A03', binding=binding, sources=sources,
                comparison=comparison, experiment=experiment)
    path = f'artifacts/learner-profile/{VERSION}/{sha(encode(base))}.json'

    def check(record):
        validate(record)
        require(all(record[k] == v for k,v in base.items()), 'E_LONG_BINDING')
        analysis = record['analysis']
        claims = [row for key,rows in analysis.items() if isinstance(rows,list) and key != 'hypothesis_updates' for row in rows]
        claims += [analysis['comparability']['rationale']]
        updates = analysis['hypothesis_updates']
        expected = [f'/analysis/provisional_hypotheses/{i}' for i in range(len(previous['analysis']['provisional_hypotheses']))]
        require(sorted(u['prior_pointer'] for u in updates) == sorted(expected), 'E_LONG_HYPOTHESES')
        for update in updates:
            require({'artifact':'previous','pointer':update['prior_pointer']} in update['rationale']['support'], 'E_LONG_HYPOTHESIS_SUPPORT')
            claims.append(update['rationale'])
        for claim in claims:
            for support in claim['support']:
                plan.pointer(context[support['artifact']], support['pointer'])
        require(any(s['artifact']=='procedural_evidence' for r in analysis['procedural_and_assessment_quality_limitations'] for s in r['support']), 'E_LONG_PROCEDURAL_SUPPORT')
        return record

    try:
        record = check(decode(guard('context.read', lambda:publication.read_published(root,path)),publication.MAX_BYTES))
    except FileNotFoundError:
        analysis = guard('learner.process', lambda:analyze(deepcopy(context),deepcopy(comparison),deepcopy(experiment)))
        record = check({**base,'analysis':analysis})
    # Re-read all exact references before publication. No model retry on any failure.
    for key in ('previous','plan','session'):
        reference = sources[key][{'previous':'profile','plan':'plan','session':'report'}[key]]
        require(read(reference) == context[key], 'E_LONG_CONTEXT_CHANGED')
    profile.verify_assessment(root, registry, principal, initial)
    profile.verify_assessment(root, registry, principal, subsequent)
    require(read(sources['chronology']) == chronology and read(sources['procedural_evidence']) == procedural, 'E_LONG_CONTEXT_CHANGED')
    runner.verify()
    for assessor in assessors:
        assessor.context()
    for (artifact_path, artifact_sha256), value in list(snapshots.items()):
        require(read(dict(artifact_path=artifact_path, artifact_sha256=artifact_sha256)) == value, 'E_LONG_CONTEXT_CHANGED')
    receipt = guard('artifact.persist', lambda:publication.persist(root,path,encode(record)))
    handoff = dict(contract_version=VERSION,agent_id='A03',event='LearnerProfileUpdated',binding=binding,
                   profile={k:receipt[k] for k in ('artifact_path','artifact_sha256')},previous=sources['previous'],adaptation='A04-decision-required')
    validate(handoff,'handoff')
    return handoff
