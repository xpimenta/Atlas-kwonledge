"""A04 continuous adaptation: bounded custody, asynchronous native packet, no dispatch."""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from . import adaptive, plan
from ..assessment import custody
from ..learner_profile import prospective
from ..curriculum import publication, multi_unit
from ..identity import authorization
from ..extraction.contract import require, encode, decode, sha

VERSION = '0.3.0'
SCHEMA = json.loads(Path(__file__).with_name('learning-plan-0.3.0.schema.json').read_text())
INSTRUCTIONS = Path(__file__).resolve().parents[2] / 'agents/a04-learning-strategist/skills/adapt-learning/CONTINUOUS.md'


def validate(value, definition='adaptive_plan'):
    Draft202012Validator({'$ref':'#/$defs/'+definition, '$defs':SCHEMA['$defs']}).validate(value)


def output_schema():
    def expand(node):
        if isinstance(node, list): return [expand(v) for v in node]
        if not isinstance(node, dict): return node
        if '$ref' in node: return expand(SCHEMA['$defs'][node['$ref'].split('/')[-1]])
        return {k:expand(v) for k,v in node.items()}
    return {'$schema':SCHEMA['$schema'], **expand(SCHEMA['$defs']['adaptation'])}


def profile_schema(value, definition='profile'):
    schema = json.loads(Path(__file__).parents[1].joinpath('learner_profile/learner-profile-0.4.0.schema.json').read_text())
    Draft202012Validator({'$ref':'#/$defs/'+definition,'$defs':schema['$defs']}).validate(value)


def issue(producer, source, source_root_id, recipient_principal, target_root_id):
    """A03 verifies its own existing publication; never performs new analysis."""
    require(isinstance(producer, custody.Received), 'E_CONTINUOUS_A03_REQUIRED')
    profile_schema(source, 'handoff')
    def missing(_): require(False, 'E_CONTINUOUS_MISSING_PROFILE')
    require(producer.complete(missing) == source, 'E_CONTINUOUS_SOURCE')
    upstream = producer.load()
    require(source_root_id == upstream['target_root_id'], 'E_CONTINUOUS_ROOT')
    authorization.authorize(producer.registry(), {**source['binding'], 'principal_id':recipient_principal, 'operation':'context.read'})
    documents = {r['artifact_path']:r for r in upstream['documents']}
    for r in (source['profile'], source['custody']['receipt']): documents[r['artifact_path']] = r
    require(len(documents) <= custody.MAX_DOCUMENTS, 'E_CUSTODY_LIMIT')
    receipt = dict(contract_version='0.1.0',agent_id='A03',issuer_principal=producer.principal,
                   recipient_principal=recipient_principal,source_root_id=source_root_id,
                   target_root_id=target_root_id,binding=source['binding'],source=source,
                   documents=[documents[k] for k in sorted(documents)])
    validate_receipt(receipt)
    path='artifacts/custody/a03/0.1.0/'+sha(encode(receipt))+'.json'
    r=producer.guard('artifact.persist',lambda:publication.persist(producer.root,path,encode(receipt)))
    return {k:r[k] for k in ('artifact_path','artifact_sha256')}


def validate_receipt(value):
    schema=json.loads(Path(__file__).with_name('custody-0.1.0.schema.json').read_text())
    Draft202012Validator(schema).validate(value)


class Received:
    def __init__(self, root, registry, principal, target_root_id, trusted_delivery, authority):
        self.root,self.registry,self.principal=Path(root),registry,principal
        self.target_root_id,self.trusted_delivery=target_root_id,trusted_delivery
        self.authority=deepcopy(authority)

    def guard(self, operation, effect):
        return authorization.guarded(self.registry,{**self.binding,'principal_id':self.principal,'operation':operation},self.binding,effect)

    def context(self):
        delivery=deepcopy(self.trusted_delivery())
        require(set(delivery)=={'receipt','issuer_principal','recipient_principal','source_root_id','target_root_id','binding'},'E_CUSTODY_TRUST')
        require(delivery['recipient_principal']==self.principal and delivery['target_root_id']==self.target_root_id,'E_CUSTODY_RECIPIENT')
        self.binding=delivery['binding']
        validate(self.authority,'authority')
        require(self.authority['binding']==self.binding,'E_ADAPT_OWNER')
        def raw(reference):
            require(Path(reference['artifact_path']).name not in ('answer-key.json','keyset.json'),'E_CUSTODY_KEY')
            data=self.guard('context.read',lambda:publication.read_published(self.root,reference['artifact_path']))
            require(sha(data)==reference['artifact_sha256'],'E_CUSTODY_DIGEST')
            value=decode(data,publication.MAX_BYTES)
            require(not isinstance(value,dict) or 'keys' not in value,'E_CUSTODY_KEY')
            return value
        receipt=raw(delivery['receipt']);validate_receipt(receipt)
        require(all(receipt[k]==delivery[k] for k in delivery if k!='receipt'),'E_CUSTODY_TRUST')
        authorization.authorize(self.registry(),{**self.binding,'principal_id':delivery['issuer_principal'],'operation':'context.read'})
        allowed={r['artifact_path']:r for r in receipt['documents']}
        require(len(allowed)==len(receipt['documents']),'E_CUSTODY_CONFLICT')
        def read(reference):
            locator={k:reference[k] for k in ('artifact_path','artifact_sha256')}
            require(allowed.get(reference['artifact_path'])==locator,'E_CUSTODY_ALLOWLIST')
            return raw(locator)
        source=receipt['source'];profile_schema(source,'handoff')
        learner=read(source['profile']);profile_schema(learner)
        upstream=read(source['custody']['receipt']);custody.validate(upstream)
        require(upstream['recipient_principal']==receipt['issuer_principal'] and upstream['target_root_id']==receipt['source_root_id'],'E_CONTINUOUS_PROVENANCE')
        expected=dict(receipt=source['custody']['receipt'],issuer_principal=upstream['issuer_principal'],source_root_id=upstream['source_root_id'],target_root_id=upstream['target_root_id'],verification='trusted-custodial-attestation;public-evidence-independently-checked')
        require(source['custody']==learner['custody']==expected,'E_CONTINUOUS_PROVENANCE')
        require(all(allowed.get(r['artifact_path'])==r for r in upstream['documents']),'E_CONTINUOUS_PROVENANCE')
        assignment=read(read(upstream['handoff']['result'])['assignment'])
        multi_unit.authorize_reuse(self.registry,{**self.binding,'principal_id':self.principal,'operation':'context.read'},assignment['curriculum_authorization']['units'])
        resolved={p:read(r) for p,r in allowed.items()}
        resolved[delivery['receipt']['artifact_path']]=deepcopy(receipt)
        previous=read(learner['sources']['plan'])
        # Public A06 chain is independently checked. Custodial assertions stay assertions.
        def valid_plan(value):
            (validate if value['contract_version']==VERSION else adaptive.validate)(value)
        def valid_prior(value):
            from ..learner_profile import longitudinal
            (profile_schema if value['contract_version']=='0.4.0' else longitudinal.validate)(value)
        verified=prospective.interpret(read,upstream['handoff'],upstream['frozen'],upstream['procedural_reference'],previous,valid_plan,valid_prior)
        sources, prior, data, experiment, _=verified
        require(learner['sources']==sources and learner['previous']==source['previous']==prior,'E_CONTINUOUS_SOURCE')
        require(learner['binding']==source['binding']==self.binding==upstream['binding'],'E_ADAPT_OWNER')
        require(learner['metric']==data['metric'] and learner['experiment']==experiment,'E_CONTINUOUS_OBSERVATION')
        if experiment['status']=='unevaluable':require(learner['analysis']['hypothesis_disposition']=='inconclusive','E_ANALYST_UNEVALUABLE')
        for name,claims in learner['analysis'].items():
            if name!='hypothesis_disposition':
                for claim in claims:
                    for support in claim['support']:plan.pointer(data[support['artifact']],support['pointer'])
        curriculum=read(previous['curriculum'])
        multi_unit.validate(curriculum)
        provenance=dict(receipt=delivery['receipt'],issuer_principal=delivery['issuer_principal'],source_root_id=delivery['source_root_id'],target_root_id=self.target_root_id,verification='trusted-custodial-attestation;public-evidence-independently-checked')
        return dict(profile=learner,previous=previous,curriculum=curriculum,scope=assignment['curriculum_authorization']['objectives']),source,provenance,resolved

    def prepare(self):
        evidence,source,provenance,resolved=self.context()
        base=dict(contract_version=VERSION,agent_id='A04',binding=self.binding,source=source,
                  previous=evidence['profile']['sources']['plan'],curriculum=evidence['previous']['curriculum'],
                  authority=deepcopy(self.authority),previous_experiment=deepcopy(evidence['profile']['experiment']),
                  previous_metric=deepcopy(evidence['profile']['metric']),custody=provenance,
                  limitations=SCHEMA['$defs']['adaptive_plan']['properties']['limitations']['const'])
        packet=dict(stage='continuous-adaptation',instructions=INSTRUCTIONS.read_text(),data=evidence,
                    authority=deepcopy(self.authority),custody=provenance,resolved_references=resolved,output_schema=output_schema())
        base['packet_sha256']=sha(encode(packet))
        return base,packet

    def complete(self, response=None):
        base,packet=self.prepare()
        path=f'artifacts/learning-plan/{VERSION}/{sha(encode(base))}.json'
        def check(record):
            validate(record)
            require(all(record[k]==v for k,v in base.items()),'E_ADAPT_BINDING')
            evidence=packet['data'];authority=self.authority
            draft = record['adaptation']
            require(draft['decision'] in authority['allowed_decisions'], 'E_ADAPT_AUTHORITY')
            elements = draft['strategy_elements']
            for element in elements:
                require(element['previous_pointer'].startswith('/adaptation/'), 'E_ADAPT_ELEMENT')
                plan.pointer(evidence['previous'], element['previous_pointer'])
            require(draft['decision'] not in ('maintain','defer') or all(e['action']=='preserve' for e in elements), 'E_ADAPT_MAINTAIN')
            require(draft['decision'] not in ('adjust','replace') or any(e['action']=='change' for e in elements), 'E_ADAPT_CHANGE')
            priorities = draft['priorities']
            ids = [p['objective_id'] for p in priorities]
            require(len(set(ids)) == len(ids) and [p['priority'] for p in priorities] == list(range(1,len(ids)+1)), 'E_ADAPT_PRIORITIES')
            scope = evidence['scope']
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
            record=check(decode(self.guard('context.read',lambda:publication.read_published(self.root,path)),publication.MAX_BYTES))
        except FileNotFoundError:
            if response is None:
                self.guard('learner.process',lambda:None)
                return dict(packet=packet,packet_sha256=sha(encode(packet)))
            validate(response,'response')
            require(set(response)=={'packet_sha256','adaptation'} and response['packet_sha256']==sha(encode(packet)),'E_CONTINUOUS_RESPONSE')
            self.guard('learner.process',lambda:None)
            record=check({**base,'adaptation':deepcopy(response['adaptation'])})
        require(self.prepare()==(base,packet),'E_ADAPT_CONTEXT_CHANGED')
        receipt=self.guard('artifact.persist',lambda:publication.persist(self.root,path,encode(record)))
        result=dict(contract_version=VERSION,agent_id='A04',event='LearningPlanUpdated',binding=self.binding,
                    plan={k:receipt[k] for k in ('artifact_path','artifact_sha256')},previous=base['previous'],
                    downstream=SCHEMA['$defs']['adaptive_handoff']['properties']['downstream']['const'])
        validate(result,'adaptive_handoff')
        return result
