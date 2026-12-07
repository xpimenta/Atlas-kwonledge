"""Bounded A06 diagnostic. Semantic generation and judgment belong to native A06."""
from copy import deepcopy
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from referencing import Resource
from ..extraction.contract import decode, encode, require, sha
from ..identity import authorization
from ..curriculum import multi_unit, publication

VERSION = '0.1.0'
MULTI_VERSION = '0.3.0'
PROSPECTIVE_VERSION = '0.4.0'
TARGETED_VERSION = '0.5.0'
PROSPECTIVE_VERSIONS = (PROSPECTIVE_VERSION, TARGETED_VERSION)
SCHEMAS = {version: json.loads(Path(__file__).with_name(f'assessment-{version}.schema.json').read_text())
           for version in (VERSION, '0.2.0', MULTI_VERSION, *PROSPECTIVE_VERSIONS)}
SCHEMA = SCHEMAS[VERSION]  # Preserve the historical schema/default for existing callers.
for schema in SCHEMAS.values():
    Draft202012Validator.check_schema(schema)
REGISTRY = multi_unit.REGISTRY.with_resources(
    (schema['$id'], Resource.from_contents(schema)) for schema in SCHEMAS.values())


def validate(value, definition, version=None):
    version = version or (value.get('contract_version', VERSION) if isinstance(value, dict) else VERSION)
    require(isinstance(version, str) and version in SCHEMAS, 'E_CONTRACT_VERSION')
    Draft202012Validator({'$ref': SCHEMAS[version]['$id'] + '#/$defs/' + definition},
                        registry=REGISTRY).validate(value)


def verified_context(root, review_request, review_digest, data_class, curriculum_authorization):
    """Use only inside a guarded context.read; reconstruct the full A02 lineage."""
    request = publication.prepare(root, review_request, review_digest, data_class, curriculum_authorization)
    curriculum = publication.verify_curriculum(root, request, review_request['sources'])
    knowledge, record = publication.verify_knowledge(root, review_request, review_digest, data_class)
    return record, decode(publication.read_published(root, curriculum['artifact_path']), publication.MAX_BYTES), knowledge, curriculum


class Diagnostic:
    """Trusted caller provides current registry, principal, context inputs and status.

    Callbacks run synchronously. No provider SDK, routing engine or keyword grader.
    Storage and callback authenticity remain the caller's trust boundary.
    On 0.3.0 the loader supplies ordered original A02 unit inputs, never a record.
    """
    def __init__(self, root, current_registry, principal, assignment, context_loader, evidence_status,
                 scope_authorization=None, prospective_verification=None, *, continuous_delivery=None,
                 submitted_response=None, current_assessment_scope=None):
        validate(assignment, 'assignment')
        require(assignment['evidence_status'] == evidence_status, 'E_EVIDENCE_STATUS')
        self.version = assignment['contract_version']
        self.prospective_verification = deepcopy(prospective_verification)
        require(continuous_delivery is None or self.version == TARGETED_VERSION, 'E_CONTINUOUS_ASSESSMENT_VERSION')
        self.continuous_delivery = continuous_delivery
        self.submitted_response = submitted_response
        self.current_assessment_scope = current_assessment_scope
        self.scope_authorization = deepcopy(scope_authorization)
        if self.version in ('0.2.0', MULTI_VERSION, *PROSPECTIVE_VERSIONS):
            validate(scope_authorization, 'scope-authorization', self.version)
            fields = SCHEMAS[self.version]['$defs']['scope-authorization']['properties']
            require(scope_authorization == {k: assignment[k] for k in fields if k in assignment},
                    'E_SCOPE_AUTHORIZATION')
        if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
            auth = assignment['curriculum_authorization']
            multi_unit.validate(auth, 'authorization')
            require(assignment['binding'] == auth['binding'], 'E_RESOURCE_OWNER')
            require(assignment['competency'] == auth['competency'], 'E_COMPETENCY_SCOPE')
        self.root = Path(root)
        self.registry = current_registry
        self.principal = principal
        self.assignment = deepcopy(assignment)
        self.loader = context_loader
        self.base = {k: self.assignment[k] for k in ('contract_version', 'assignment_id', 'binding')}

    def guard(self, operation, effect):
        request = {**self.assignment['binding'], 'principal_id': self.principal, 'operation': operation}
        if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
            multi_unit.authorize_reuse(self.registry, request, self.assignment['curriculum_authorization']['units'])
        if self.version == '0.2.0' and 'public_knowledge' in self.assignment:
            public = authorization.reuse_public(self.registry, {**request, 'operation': 'knowledge.reuse'},
                                                self.assignment['public_knowledge'])
            require(public['artifact_sha256'] == self.assignment['knowledge']['artifact_sha256'],
                    'E_PUBLIC_KNOWLEDGE_BINDING')
        return authorization.guarded(self.registry, request, self.assignment['binding'], effect)

    def context(self):
        if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
            def load():
                reference = self.assignment['curriculum']
                runner = multi_unit.Curriculum(self.root, self.registry, self.principal,
                                               self.assignment['curriculum_authorization'], self.loader())
                receipt, curriculum = runner.verify_record(reference['artifact_sha256'])
                require(reference['artifact_path'] == receipt['artifact_path'], 'E_CONTEXT_BINDING')
                return curriculum['units'], curriculum
            return self.guard('context.read', load)
        knowledge, curriculum, kr, cr = self.guard('context.read', self.loader)
        for name, reference in (('knowledge', kr), ('curriculum', cr)):
            require(self.assignment[name] == {k: reference[k] for k in ('artifact_path', 'artifact_sha256')},
                    'E_CONTEXT_BINDING')
        publication.validate(knowledge, publication.VALIDATED)
        publication.validate(curriculum, publication.CURRICULUM)
        if self.version == '0.2.0':
            # Exact trusted authorization, not a title/keyword comparison or semantic validator.
            auth = self.assignment['curriculum_authorization']
            publication.validate(auth, publication.CURRICULUM, 'authorization')
            require(self.assignment['competency'] == auth['competency'], 'E_COMPETENCY_SCOPE')
            require(curriculum['authorization'] == auth, 'E_CURRICULUM_AUTHORIZATION')
            require(knowledge['scope'] == auth['scope'], 'E_CURRICULUM_SCOPE')
            require(set(curriculum['assessments']) == set(auth['objectives']), 'E_OBJECTIVE_SET')
            require(curriculum['validated_path'] == self.assignment['knowledge']['artifact_path'] and
                    auth['validated_sha256'] == self.assignment['knowledge']['artifact_sha256'],
                    'E_CONTEXT_BINDING')
            for name, value in (('knowledge', knowledge), ('curriculum', curriculum)):
                require(sha(encode(value)) == self.assignment[name]['artifact_sha256'], 'E_CONTEXT_BINDING')
            if 'public_knowledge' in self.assignment:
                require(knowledge['data_class'] == 'authorized-public', 'E_PUBLIC_KNOWLEDGE_CLASS')
            else:
                require(knowledge['data_class'] == self.assignment['data_class'], 'E_PUBLIC_REUSE_REQUIRED')
        return knowledge, curriculum

    def path(self, stage):
        return f"artifacts/assessment/{self.version}/{self.assignment['binding']['learner_id']}/{self.assignment['binding']['goal_id']}/{self.assignment['assignment_id']}/{stage}.json"

    def save(self, stage, value, definition):
        validate(value, definition)
        return self.guard('artifact.persist', lambda: publication.persist(self.root, self.path(stage), encode(value)))

    def read(self, stage, definition):
        value = self.guard('context.read', lambda: decode(publication.read_published(self.root, self.path(stage)), publication.MAX_BYTES))
        validate(value, definition)
        require(all(value[k] == v for k, v in self.base.items()), 'E_ASSESSMENT_BINDING')
        return value

    def reference(self, stage, value):
        return {'artifact_path': self.path(stage), 'artifact_sha256': sha(encode(value))}

    def check_keys(self, plan, knowledge, curriculum):
        validate(plan, 'keyset')
        require(all(plan[k] == v for k, v in self.base.items()), 'E_ASSESSMENT_BINDING')
        require(plan['assignment_sha256'] == sha(encode(self.assignment)), 'E_ASSIGNMENT_DIGEST')
        items = plan['items']
        require(len({i['item_id'] for i in items}) == len(items), 'E_ITEM_IDS')
        if self.version != TARGETED_VERSION:
            require({i['dimension'] for i in items} == {'recall', 'understanding', 'application'}, 'E_DIMENSIONS')
        require(set(plan['keys']) == {i['item_id'] for i in items}, 'E_KEY_SET')
        if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
            texts = {u['reference']['artifact_sha256']: u['validated_knowledge']['raw_candidate']['text']
                     for u in knowledge}
        for item in items:
            if self.version == '0.2.0':
                require(item['objective_id'] in self.assignment['curriculum_authorization']['objectives'],
                        'E_UNAUTHORIZED_OBJECTIVE')
            objective = curriculum['assessments'].get(item['objective_id'])
            require(objective is not None and objective['contribution'] is not None, 'E_UNCOVERED_OBJECTIVE')
            # Exact excerpts bind support; native A06 still checks semantic entailment and ambiguity.
            key = plan['keys'][item['item_id']]
            require(len({c['criterion_id'] for c in key['criteria']}) == len(key['criteria']), 'E_CRITERION_IDS')
            for supported in [item, *key['criteria']]:
                if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
                    for excerpt in supported['support']:
                        unit = excerpt['unit_sha256']
                        require(unit in objective['supporting_units'], 'E_SUPPORT_UNIT')
                        require(excerpt['quote'] in texts[unit], 'E_UNSUPPORTED_ITEM')
                else:
                    require(supported['support'] in knowledge['raw_candidate']['text'], 'E_UNSUPPORTED_ITEM')

    def learner_view(self, plan):
        return {**self.base, 'keyset_sha256': sha(encode(plan)), 'instructions': 'Answer independently in your own words, without consultation. No teaching or feedback until submission.',
                'items': [{k: i[k] for k in ('item_id', 'prompt')} for i in plan['items']]}

    def generation_input(self):
        """Guarded input handoff immediately before a native semantic turn."""
        rules = None
        if self.version in PROSPECTIVE_VERSIONS:
            from . import prospective
            record = prospective.verified_plan(self)
            if self.continuous_delivery is not None:
                rules = prospective.content_rules(record)
        knowledge, curriculum = self.context()
        if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
            require(curriculum['coverage'] != 'uncovered', 'E_INSUFFICIENT_COVERAGE')
        if rules is not None:
            objective = curriculum['assessments'].get(rules['objective_id'])
            require(objective is not None and objective['contribution'] is not None and
                    objective['supporting_units'], 'E_INSUFFICIENT_CONSTRUCT_COVERAGE')
        self.save('assignment', self.assignment, 'assignment')
        try:
            self.read('answer-key', 'keyset')
        except FileNotFoundError:
            return self.guard('learner.process', lambda: {
                'assignment': deepcopy(self.assignment), 'assignment_sha256': sha(encode(self.assignment)),
                'knowledge': knowledge, 'curriculum': curriculum,
                **({'coverage_requirements': rules} if rules is not None else {})})
        return {'existing_assessment': self.freeze(lambda *_: None)}

    def grading_input(self, responses_sha256):
        plan, _, _ = self.recover()
        responses = self.read('responses', 'responses')
        require(sha(encode(responses)) == responses_sha256, 'E_RESPONSE_DIGEST')
        self.submit(responses)
        try:
            self.read('result', 'result')
        except FileNotFoundError:
            return self.guard('learner.process', lambda: {'keyset': plan, 'responses': responses,
                'keyset_sha256': sha(encode(plan)), 'responses_sha256': responses_sha256})
        return {'existing_handoff': self.complete(lambda *_: None, responses_sha256)}

    def freeze(self, generate):
        if self.version in PROSPECTIVE_VERSIONS:
            from . import prospective
            prospective.verified_plan(self)
        knowledge, curriculum = self.context()
        if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
            require(curriculum['coverage'] != 'uncovered', 'E_INSUFFICIENT_COVERAGE')
        self.save('assignment', self.assignment, 'assignment')
        try:
            plan = self.read('answer-key', 'keyset')
        except FileNotFoundError:
            plan = self.guard('learner.process', lambda: generate(deepcopy(self.assignment), deepcopy(knowledge), deepcopy(curriculum)))
            if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
                require(plan is not None, 'E_INSUFFICIENT_COVERAGE')
                knowledge, curriculum = self.context()
        if self.continuous_delivery is not None:
            prospective.verified_plan(self)
        self.check_keys(plan, knowledge, curriculum)
        self.save('answer-key', plan, 'keyset')
        assessment = self.learner_view(plan)
        self.save('assessment', assessment, 'assessment')
        return assessment

    def recover(self):
        knowledge, curriculum = self.context()
        assignment = self.read('assignment', 'assignment')
        require(assignment == self.assignment, 'E_ASSIGNMENT_DIGEST')
        plan = self.read('answer-key', 'keyset')
        self.check_keys(plan, knowledge, curriculum)
        assessment = self.read('assessment', 'assessment')
        require(assessment == self.learner_view(plan), 'E_ASSESSMENT_INTEGRITY')
        return plan, assessment, curriculum

    def freeze_membership(self, select):
        from . import prospective
        return prospective.freeze(self, select)

    def submit(self, responses):
        plan, assessment, _ = self.recover()
        if self.version in PROSPECTIVE_VERSIONS:
            from . import prospective
            prospective.verify(self)
            if self.continuous_delivery is not None:
                require(self.submitted_response is not None and
                        self.submitted_response() == responses, 'E_EXTERNAL_SUBMISSION')
        validate(responses, 'responses')
        require(all(responses[k] == v for k, v in self.base.items()), 'E_ASSESSMENT_BINDING')
        require(responses['assessment_sha256'] == sha(encode(assessment)), 'E_ASSESSMENT_DIGEST')
        require(set(responses['answers']) <= {i['item_id'] for i in plan['items']}, 'E_UNKNOWN_ANSWER')
        self.guard('learner.process', lambda: None)
        return self.save('responses', deepcopy(responses), 'responses')

    def score(self, plan, responses, grading):
        validate(grading, 'grading')
        require(grading['contract_version'] == self.version, 'E_ASSESSMENT_BINDING')
        require(grading['keyset_sha256'] == sha(encode(plan)) and grading['responses_sha256'] == sha(encode(responses)), 'E_GRADING_BINDING')
        require(set(grading['items']) == set(responses['answers']), 'E_GRADING_SET')
        scores = []
        for item in plan['items']:
            iid = item['item_id']
            judgments = grading['items'].get(iid, {})
            if iid in responses['answers']:
                require(set(judgments) == {c['criterion_id'] for c in plan['keys'][iid]['criteria']}, 'E_CRITERION_SET')
                for j in judgments.values():
                    require(not j['met'] or bool(j['quote'].strip()), 'E_GRADE_EVIDENCE')
                    require(j['quote'] in responses['answers'][iid], 'E_GRADE_EVIDENCE')
            scores.append({**{k: item[k] for k in ('item_id', 'dimension', 'objective_id')},
                           'status': 'answered' if iid in responses['answers'] else 'missing',
                           'earned': sum(int(j['met']) for j in judgments.values()), 'possible': len(plan['keys'][iid]['criteria']), 'judgments': judgments})
        earned = sum(i['earned'] for i in scores)
        possible = sum(i['possible'] for i in scores)
        percentage = round(100 * earned / possible, 2)
        classification = next(label for threshold, label in [(40, 'Insuficiente'), (60, 'Básico'), (80, 'Intermediário'), (90, 'Proficiente'), (101, 'Avançado')] if percentage < threshold)
        result = {**self.base, 'agent_id': 'A06', 'assignment': self.reference('assignment', self.assignment),
                'keyset': self.reference('answer-key', plan), 'assessment': self.reference('assessment', self.learner_view(plan)),
                'responses': self.reference('responses', responses), 'evidence_status': self.assignment['evidence_status'],
                'items': scores, 'earned': earned, 'possible': possible, 'percentage': percentage}
        if self.version == TARGETED_VERSION:
            result['purpose'] = self.assignment['purpose']
        else:
            result['classification'] = classification
        return result

    def complete(self, judge, responses_sha256):
        plan, _, curriculum = self.recover()
        responses = self.read('responses', 'responses')
        require(sha(encode(responses)) == responses_sha256, 'E_RESPONSE_DIGEST')
        # Revalidate stored submissions and detect corruption before native semantic processing.
        self.submit(responses)
        try:
            result = self.read('result', 'result')
            grading = {'contract_version': self.version, 'keyset_sha256': sha(encode(plan)),
                       'responses_sha256': sha(encode(responses)), 'unambiguous': True,
                       'items': {i['item_id']: i['judgments'] for i in result['items'] if i['status'] == 'answered'}}
        except FileNotFoundError:
            grading = self.guard('learner.process', lambda: judge(deepcopy(plan), deepcopy(responses)))
            result = self.score(plan, responses, grading)
            if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
                _, curriculum = self.context()
        require(result == self.score(plan, responses, grading), 'E_RESULT_INTEGRITY')
        if self.continuous_delivery is not None:
            self.submit(responses)
        receipt = self.save('result', result, 'result')
        evidence = {**self.base, 'agent_id': 'A06', 'result': {k: receipt[k] for k in ('artifact_path', 'artifact_sha256')},
                    'curriculum': self.assignment['curriculum'],
                    'evidence_status': self.assignment['evidence_status'], 'observations': result['items'], 'coverage': 'partial',
                    'mastery': 'insufficient-evidence', 'retention': 'not-assessed',
                    'reasoning': 'not-separately-assessed', 'interpretation_owner': 'A03'}
        if self.version == TARGETED_VERSION:
            evidence.update(purpose=self.assignment['purpose'], reasoning='targeted-item-observations-only')
        if self.version in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
            evidence['curriculum_context'] = {
                'assessments': curriculum['assessments'],
                'unresolved_contradictions': curriculum['unresolved_contradictions'],
                'units': [{
                    'reference': {k: unit['reference'][k] for k in ('artifact_path', 'artifact_sha256')},
                    'raw_coverage_gaps': unit['validated_knowledge']['raw_coverage_gaps'],
                    'limitations': unit['validated_knowledge']['raw_candidate']['limitations'],
                    'apparent_contradictions': unit['apparent_contradictions'],
                } for unit in curriculum['units']],
            }
        else:
            evidence.update(knowledge=self.assignment['knowledge'],
                            gaps=curriculum['raw_coverage_gaps'] + [v['gap'] for v in curriculum['assessments'].values()])
        evidence_receipt = self.save('competency-evidence', evidence, 'competency-evidence')
        handoff = {**self.base, 'agent_id': 'A06', 'event': 'AssessmentCompleted',
                   'result': {k: receipt[k] for k in ('artifact_path', 'artifact_sha256')},
                   'competency_evidence': {k: evidence_receipt[k] for k in ('artifact_path', 'artifact_sha256')}}
        validate(handoff, 'handoff')
        return handoff


def main(argv=None):
    """Thin native handoff CLI; no semantic engine or provider calls."""
    import sys
    from jsonschema import ValidationError
    from ..extraction.cli import read_input
    from ..research.cli import _SafeArgumentParser, _fail
    from ..research.persistence import PublicationUnverifiedError
    from ..extraction.contract import Rejected
    from ..review import knowledge

    parser = _SafeArgumentParser(prog='python -m contracts.assessment.diagnostic')
    parser.add_argument('command', choices=['prepare', 'freeze', 'submit', 'grade-input', 'complete', 'membership-input', 'freeze-membership', 'verify-membership'])
    for name in ('workspace-root', 'registry', 'principal', 'assignment', 'upstream', 'evidence-status'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--responses-sha256')
    parser.add_argument('--scope-authorization')
    parser.add_argument('--prospective-verification')
    args = parser.parse_args(argv)
    try:
        assignment = read_input(args.assignment, decode)

        def loader():
            upstream = read_input(args.upstream, decode)
            if assignment.get('contract_version') in (MULTI_VERSION, *PROSPECTIVE_VERSIONS):
                return upstream
            review_request = knowledge.prepare(args.workspace_root, upstream['extraction_assignment'],
                                               upstream['originals'], upstream['data_class'],
                                               upstream['review_authorization'])
            return verified_context(args.workspace_root, review_request, upstream['review_sha256'],
                                    upstream['data_class'], upstream['curriculum_authorization'])
        diagnostic = Diagnostic(args.workspace_root, lambda: read_input(args.registry, decode), args.principal,
                                assignment, loader, args.evidence_status,
                                read_input(args.scope_authorization, decode) if args.scope_authorization else None,
                                read_input(args.prospective_verification, decode) if args.prospective_verification else None)
        if args.command in ('membership-input', 'verify-membership'):
            from . import prospective
            result = prospective.selection_input(diagnostic) if args.command == 'membership-input' else prospective.verify(diagnostic)
        elif args.command == 'prepare':
            result = diagnostic.generation_input()
        elif args.command == 'grade-input':
            result = diagnostic.grading_input(args.responses_sha256)
        else:
            draft = decode(sys.stdin.buffer.read(publication.MAX_BYTES + 1), publication.MAX_BYTES)
            if args.command == 'freeze-membership':
                result = diagnostic.freeze_membership(lambda *_: draft)
            elif args.command == 'freeze':
                try:
                    existing = diagnostic.read('answer-key', 'keyset')
                except FileNotFoundError:
                    pass
                else:
                    require(existing == draft, 'E_PUBLICATION_COLLISION')
                result = diagnostic.freeze(lambda *_: draft)
            elif args.command == 'submit':
                result = diagnostic.submit(draft)
            else:
                result = diagnostic.complete(lambda *_: draft, args.responses_sha256)
        if diagnostic.version == TARGETED_VERSION and args.command in ('prepare', 'membership-input', 'grade-input'):
            from .semantic_packets import packet
            if not any(key.startswith('existing_') for key in result):
                stage = {'prepare': 'generation', 'membership-input': 'selection', 'grade-input': 'grading'}[args.command]
                result = packet(stage, result)
        sys.stdout.buffer.write(encode(result) + b'\n')
    except PublicationUnverifiedError:
        return _fail('E_PUBLISH_UNVERIFIED', 'Reconcile the same stage before retrying.')
    except Rejected as error:
        return _fail(error.code, 'The A06 diagnostic contract rejected this operation.')
    except ValidationError:
        return _fail('E_SCHEMA', 'Invalid A06 input or semantic output.')
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, RecursionError):
        return _fail('E_DIAGNOSTIC', 'Check authorized inputs and existing stage integrity.')
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
