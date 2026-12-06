"""Offline A00 checkpoint/preflight helper. No dispatch, polling or semantic calls."""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from ..extraction.contract import require, encode, decode, sha
from ..curriculum import publication
from ..identity import authorization
from ..learner_profile import profile
from ..learning_plan import plan, adaptive

SCHEMA = json.loads(Path(__file__).with_name('operational-state-0.1.0.schema.json').read_text())
Draft202012Validator.check_schema(SCHEMA)


def validate(state):
    Draft202012Validator(SCHEMA).validate(state)
    authorization.validate(state['binding'], 'binding')
    expected = ('A03','analyze-learner') if state['stage']=='analysis' else (('A04','adapt-learning') if state['stage'] in ('deferred','blocked') else ('A04','plan-learning'))
    require((state['agent_id'],state['responsibility'])==expected, 'E_ROLE')
    require(state['hops'] <= state['hop_limit'], 'E_HOP_LIMIT')
    if state['stage']=='analysis':
        profile.diagnostic.validate(state['input'], 'handoff', '0.3.0')
    elif state['stage'] in ('deferred','blocked'):
        adaptive.validate(state['input'], 'adaptive_handoff')
    else:
        profile.validate_schema(state['input'], 'handoff')
    require(state['input']['binding']==state['binding'], 'E_OWNER')
    require((state['completion']=='verified') == (state['stage'] in ('complete','deferred','blocked')), 'E_COMPLETION_STAGE')


def guard(registry, principal, state, operation, effect):
    return authorization.guarded(registry, {**state['binding'], 'principal_id':principal,
                                           'operation':operation}, state['binding'], effect)


def missing(*args):
    require(False, 'E_COMPLETION_NOT_PUBLISHED_NO_SEMANTIC_RETRY')


def start(root, registry, principal, assignment_id, handoff):
    source, _, _, _ = profile.verify_assessment(root, registry, principal, handoff)
    state = dict(contract_version='0.1.0', assignment_id=assignment_id, binding=source['binding'],
                 stage='analysis', agent_id='A03', responsibility='analyze-learner',
                 input=source, output=None, delivery='not-sent', completion='pending',
                 dependencies=[], pending_authorizations=['dispatch'], blockers=[],
                 interruption_reason=None, hops=0, hop_limit=2, events={}, history=[], revision=0,
                 previous_checkpoint=None)
    validate(state)
    return state


def eligible(root, registry, principal, state):
    validate(state)
    guard(registry, principal, state, 'context.read', lambda:None)
    require(state['stage'] in ('analysis','strategy'), 'E_TERMINAL_STAGE')
    require(not state['dependencies'] and not state['blockers'] and
            not state['pending_authorizations'] and state['interruption_reason'] is None, 'E_NOT_READY')
    require(state['delivery']=='not-sent' and state['completion']=='pending', 'E_RECONCILE_FIRST')
    require(state['hops'] < state['hop_limit'], 'E_HOP_LIMIT')
    if state['stage']=='analysis':
        profile.verify_assessment(root, registry, principal, state['input'])
    else:
        h = state['input']
        profile.validate_schema(h, 'handoff')
        record = decode(guard(registry, principal, state, 'context.read',
                              lambda:publication.read_published(root,h['profile']['artifact_path'])), publication.MAX_BYTES)
        require(profile.complete(root,registry,principal,record['source'],missing)==h, 'E_PROFILE_HANDOFF')
    return dict(assignment_id=state['assignment_id'], binding=deepcopy(state['binding']),
                agent_id=state['agent_id'], skill=state['responsibility'],
                input=deepcopy(state['input']), hop=state['hops']+1,
                instruction='Execute once within authorized scope; return exact handoff. Never delegate onward.')


def change(root, registry, principal, state, event, authority=None, verification=None):
    """Trusted operator authenticates event source and current authority; never model text."""
    validate(state)
    guard(registry, principal, state, 'learner.process', lambda:None)
    require(set(event)=={'id','kind','actor','reason','payload'}, 'E_EVENT_FIELDS')
    require(all(isinstance(event[k],str) and event[k].strip() for k in ('id','kind','actor','reason')), 'E_EVENT_FIELDS')
    digest=sha(encode(event))
    if event['id'] in state['events']:
        require(state['events'][event['id']]==digest, 'E_DUPLICATE_CONFLICT')
        return deepcopy(state)
    s=deepcopy(state); kind=event['kind']
    if kind=='authorize':
        require(event['actor']=='operator' and authority is not None, 'E_AUTHORITY')
        require(authority == dict(assignment_id=s['assignment_id'], binding=s['binding'],
                                agent_id=s['agent_id'], input_sha256=sha(encode(s['input'])),
                                dispatch=True, expenditure=False, strategic_change=False), 'E_AUTHORITY')
        require(s['delivery']=='not-sent' and s['completion']=='pending', 'E_RECONCILE_FIRST')
        require(s['pending_authorizations']==['dispatch'], 'E_PENDING_AUTHORITY')
        s['pending_authorizations']=[]
    elif kind=='prepare':
        require(event['actor']=='A00', 'E_ROLE')
        eligible(root,registry,principal,s)
        s['delivery']='uncertain'; s['hops']+=1
    elif kind=='delivered':
        require(event['actor']=='operator' and s['delivery']=='uncertain', 'E_DELIVERY')
        s['delivery']='delivered'
    elif kind=='interrupt':
        require(event['actor'] in ('operator','A00'), 'E_ROLE')
        s['interruption_reason']=event['reason']
    elif kind=='resume':
        require(event['actor']=='operator' and s['interruption_reason'] is not None, 'E_ROLE')
        s['interruption_reason']=None
        # Uncertain or delivered attempts stay ineligible; no automatic retry.
    elif kind=='block':
        require(event['actor'] in ('operator',s['agent_id']), 'E_ROLE')
        s['blockers'].append(event['reason'])
    elif kind=='complete':
        require(event['actor']==s['agent_id'] and s['delivery'] in ('uncertain','delivered') and
                s['completion']=='pending' and s['interruption_reason'] is None and
                not s['blockers'] and not s['dependencies'], 'E_COMPLETION')
        h=event['payload']; require(h['binding']==s['binding'], 'E_OWNER')
        if s['stage']=='analysis':
            require(profile.complete(root,registry,principal,s['input'],missing)==h, 'E_OUTPUT')
            s.update(stage='strategy',agent_id='A04',responsibility='plan-learning',input=h,
                     output=h,delivery='not-sent',pending_authorizations=['dispatch'])
        elif s['stage']=='strategy':
            require(verification is not None, 'E_VERIFICATION')
            require(plan.complete(root,registry,principal,s['input'],**verification,plan=missing)==h,'E_OUTPUT')
            s.update(stage='complete',output=h,completion='verified',delivery='delivered')
        else:
            require(False,'E_TRANSITION')
    else:
        require(False,'E_UNSUPPORTED_TRANSITION')
    s['events'][event['id']]=digest
    s['history'].append({**deepcopy(event), **({'authority':deepcopy(authority)} if kind=='authorize' else {})})
    validate(s)
    return s


def checkpoint(root, registry, principal, state, previous=None):
    """Immutable linear checkpoints. Single operator/writer; caller retains latest receipt."""
    validate(state)
    s=deepcopy(state)
    if previous is not None:
        old=restore(root,registry,principal,previous)
        require(old['assignment_id']==s['assignment_id'] and old['binding']==s['binding'] and
                old['revision']==s['revision'] and old['previous_checkpoint']==s['previous_checkpoint'] and
                s['history'][:len(old['history'])]==old['history'] and
                all(s['events'].get(k)==v for k,v in old['events'].items()), 'E_STALE_CHECKPOINT')
        s['revision']+=1; s['previous_checkpoint']=previous
    else:
        require(s['revision']==0 and s['previous_checkpoint'] is None, 'E_CHECKPOINT_PARENT')
    path=f"artifacts/orchestration/0.1.0/{s['assignment_id']}/{s['revision']}.json"
    receipt=guard(registry,principal,s,'artifact.persist',lambda:publication.persist(root,path,encode(s)))
    receipt['binding']=deepcopy(s['binding'])
    return restore(root,registry,principal,receipt), receipt


def restore(root, registry, principal, receipt):
    Draft202012Validator({'$ref':'#/$defs/receipt','$defs':SCHEMA['$defs']}).validate(receipt)
    guard(registry,principal,receipt,'context.read',lambda:None)
    data=publication.read_published(root,receipt['artifact_path'])
    require(sha(data)==receipt['artifact_sha256'], 'E_CHECKPOINT_DIGEST')
    s=decode(data,publication.MAX_BYTES); validate(s)
    require(s['binding']==receipt['binding'], 'E_OWNER')
    guard(registry,principal,s,'context.read',lambda:None)
    return s


def observe_adaptive(root, registry, principal, source, previous, verification, authority, assignment_id):
    """Recover a published A04 decision only; missing output stops without semantic work."""
    h=adaptive.complete(root,registry,principal,source,previous,verification,authority,missing)
    record=decode(guard(registry,principal,h,'context.read',lambda:publication.read_published(root,h['plan']['artifact_path'])),publication.MAX_BYTES)
    state=dict(contract_version='0.1.0',assignment_id=assignment_id,binding=h['binding'],
               stage='deferred' if record['adaptation']['decision']=='defer' else 'blocked',
               agent_id='A04',responsibility='adapt-learning',input=h,output=h,delivery='delivered',
               completion='verified',dependencies=[],pending_authorizations=[],
               blockers=['Historical A05/A06 incompatible'],interruption_reason=None,hops=0,hop_limit=2,
               events={},history=[],revision=0,previous_checkpoint=None)
    validate(state)
    return dict(state=state,handoff=h, next_action=None, downstream_execution='blocked',
                reason='Adaptive 0.2.0 incompatible with historical A05/A06; defer never forces a cycle')
