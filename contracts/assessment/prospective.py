"""A06 prospective membership only. No experiment evaluation or semantic engine.

Caller authenticates the separate assessment scope and supplies original A04
verification inputs. Storage is trusted, as for the historical diagnostic helpers.
"""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from .diagnostic import PROSPECTIVE_VERSIONS
from ..learning_plan import adaptive
from ..curriculum import publication
from ..extraction.contract import require, encode, decode, sha

SCHEMA = json.loads(Path(__file__).with_name('prospective-membership-0.1.0.schema.json').read_text())
Draft202012Validator.check_schema(SCHEMA)


def validate(value, definition='membership'):
    Draft202012Validator({'$ref': '#/$defs/' + definition, '$defs': SCHEMA['$defs']}).validate(value)


def path(d):
    return d.path('prospective-membership')


def verified_plan(d):
    require(d.version in PROSPECTIVE_VERSIONS, 'E_PROSPECTIVE_VERSION')
    reference = d.assignment['prospective']['plan']
    if d.continuous_delivery is not None:
        require(d.current_assessment_scope is not None and
                d.current_assessment_scope() == d.scope_authorization, 'E_CONTINUOUS_ASSESSMENT_AUTHORITY')
    data = d.guard('context.read', lambda: publication.read_published(d.root, reference['artifact_path']))
    require(sha(data) == reference['artifact_sha256'], 'E_PROSPECTIVE_PLAN_DIGEST')
    record = decode(data, publication.MAX_BYTES)
    if record.get('contract_version') == '0.3.0':
        from ..learning_plan.execution_custody import Received
        delivery = d.continuous_delivery
        require(d.version == '0.5.0' and isinstance(delivery, Received) and
                delivery.root == d.root and delivery.principal == d.principal, 'E_CONTINUOUS_ASSESSMENT_AUTHORITY')
        _, verified, _ = delivery.load(reference)
        require(verified == record and record['binding'] == d.assignment['binding'] and
                record['curriculum'] == d.assignment['curriculum'], 'E_PROSPECTIVE_PLAN_BINDING')
        return record
    require(d.continuous_delivery is None, 'E_CONTINUOUS_PLAN_VERSION')
    adaptive.validate(record)
    require(record['binding'] == d.assignment['binding'], 'E_PROSPECTIVE_OWNER')
    inputs = d.prospective_verification
    require(isinstance(inputs, dict), 'E_PROSPECTIVE_VERIFICATION')

    def no_semantics(*_):
        require(False, 'E_PROSPECTIVE_PLAN_NOT_PUBLISHED')

    recovered = adaptive.complete(d.root, d.registry, d.principal, record['source'],
                                  inputs['previous'], inputs['verification'], record['authority'], no_semantics)
    require(recovered['plan'] == reference, 'E_PROSPECTIVE_PLAN_BINDING')
    require(record['curriculum'] == d.assignment['curriculum'], 'E_PROSPECTIVE_CURRICULUM')
    return record


CONTENT_RULES = ('objective_id', 'construct', 'inclusion_rules', 'exclusion_rules')


def content_rules(record):
    metric = record['adaptation']['experiment']['metric']
    return {key: deepcopy(metric[key]) for key in CONTENT_RULES}


def context(d):
    record = verified_plan(d)
    keys, assessment, _ = d.recover()
    reference = d.assignment['prospective']['plan']
    metric = record['adaptation']['experiment']['metric']
    return dict(contract_version='0.1.0', agent_id='A06', binding=d.assignment['binding'],
                assignment=d.reference('assignment', d.assignment), assessment=d.reference('assessment', assessment),
                rubric=d.reference('answer-key', keys), plan=reference,
                authorization_id=d.assignment['prospective']['authorization_id'],
                objective_id=metric['objective_id'], construct=metric['construct'], metric=metric), keys


def check(record, base, keys):
    validate(record)
    require(all(record[k] == v for k, v in base.items()), 'E_MEMBERSHIP_BINDING')
    candidates = {(i['item_id'], c['criterion_id']): i['objective_id']
                  for i in keys['items'] for c in keys['keys'][i['item_id']]['criteria']}
    decisions = record['decisions']
    pairs = [(r['item_id'], r['criterion_id']) for r in decisions]
    require(len(pairs) == len(set(pairs)) and set(pairs) == set(candidates), 'E_MEMBERSHIP_CRITERIA')
    included = []
    for r in decisions:
        pair = (r['item_id'], r['criterion_id'])
        if r['included']:
            require(candidates[pair] == base['objective_id'], 'E_MEMBERSHIP_OBJECTIVE')
            included.append(dict(item_id=pair[0], criterion_id=pair[1]))
    included.sort(key=lambda r: (r['item_id'], r['criterion_id']))
    require(record['members'] == included and len(included) == record['denominator'] > 0,
            'E_MEMBERSHIP_DENOMINATOR')
    return record


def read(d):
    data = d.guard('context.read', lambda: publication.read_published(d.root, path(d)))
    return decode(data, publication.MAX_BYTES)


def receipt(d, record):
    value = dict(contract_version='0.1.0', agent_id='A06', event='ProspectiveMembershipFrozen',
                 binding=record['binding'], membership=dict(artifact_path=path(d), artifact_sha256=sha(encode(record))),
                 **{k: record[k] for k in ('assessment', 'rubric', 'plan', 'denominator')})
    validate(value, 'receipt')
    return value


def verify(d):
    base, keys = context(d)
    record = check(read(d), base, keys)
    return receipt(d, record)


def freeze(d, select):
    base, keys = context(d)
    try:
        record = read(d)
    except FileNotFoundError:
        # Presence, even of an empty response artifact, forbids a retrospective freeze.
        try:
            d.guard('context.read', lambda: publication.read_published(d.root, d.path('responses')))
        except FileNotFoundError:
            pass
        else:
            require(False, 'E_RETROSPECTIVE_MEMBERSHIP')
        # Native selection receives rubric and rules, never answers or prior grades.
        selection = {k: base['metric'][k] for k in CONTENT_RULES}
        decisions = d.guard('learner.process', lambda: select(deepcopy(keys), deepcopy(selection)))
        members = sorted([dict(item_id=r['item_id'], criterion_id=r['criterion_id'])
                          for r in decisions if r['included']], key=lambda r: (r['item_id'], r['criterion_id']))
        record = {**base, 'decisions': decisions, 'members': members, 'denominator': len(members)}
    check(record, base, keys)
    require(context(d) == (base, keys), 'E_MEMBERSHIP_CONTEXT_CHANGED')
    # Recheck response absence after the semantic turn; callers must serialize
    # operations on an assignment, just as historical diagnostic submission does.
    try:
        read(d)
    except FileNotFoundError:
        try:
            d.guard('context.read', lambda: publication.read_published(d.root, d.path('responses')))
        except FileNotFoundError:
            pass
        else:
            require(False, 'E_RETROSPECTIVE_MEMBERSHIP')
    d.guard('artifact.persist', lambda: publication.persist(d.root, path(d), encode(record)))
    return receipt(d, record)


def selection_input(d):
    base, keys = context(d)
    try:
        record = read(d)
    except FileNotFoundError:
        try:
            d.guard('context.read', lambda: publication.read_published(d.root, d.path('responses')))
        except FileNotFoundError:
            return d.guard('learner.process', lambda: dict(rubric=keys, rules={
                k: base['metric'][k] for k in CONTENT_RULES}))
        require(False, 'E_RETROSPECTIVE_MEMBERSHIP')
    return {'existing_receipt': receipt(d, check(record, base, keys))}
