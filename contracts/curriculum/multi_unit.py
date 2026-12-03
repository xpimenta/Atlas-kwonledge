"""Bounded A02 curriculum 0.2.0; trusted inputs, offline deterministic boundaries."""
from copy import deepcopy
from pathlib import Path
import sys

from jsonschema import ValidationError
from referencing import Resource

from . import publication as single
from ..identity import authorization as identity
from ..review import knowledge
from ..extraction.cli import read_input
from ..extraction.contract import ExtractionValidator, Rejected, decode, encode, require, sha, permits_candidate_text
from ..research.cli import _SafeArgumentParser, _fail
from ..research.persistence import PublicationUnverifiedError
from ..research.validation import FORMAT_CHECKER

VERSION = '0.2.0'
SCHEMA = decode(Path(__file__).with_name('curriculum-map-0.2.0.schema.json').read_bytes(), single.MAX_BYTES)
IDENTITY = {**identity.SCHEMA, '$id': 'https://atlas-knowledge.local/contracts/identity/identity-0.1.0.schema.json'}
REGISTRY = single.REGISTRY.with_resources((s['$id'], Resource.from_contents(s)) for s in (IDENTITY, SCHEMA))
ExtractionValidator.check_schema(SCHEMA)


def validate(value, definition=None):
    ref = SCHEMA['$id'] + ('#/$defs/' + definition if definition else '')
    ExtractionValidator({'$ref': ref}, registry=REGISTRY, format_checker=FORMAT_CHECKER).validate(value)


def authorize_reuse(current_registry, request, units):
    for ref in units:
        if 'public_knowledge' in ref:
            public = identity.reuse_public(current_registry, {**request, 'operation': 'knowledge.reuse'},
                                           ref['public_knowledge'])
            require(public['artifact_sha256'] == ref['artifact_sha256'], 'E_PUBLIC_KNOWLEDGE_BINDING')


class Curriculum:
    """Caller supplies current registry, principal and original per-unit review inputs.

    Never accept a model-created authorization or prepared request as authority.
    Reconstruct every chain at each read, publication and recovery boundary.
    """
    def __init__(self, root, current_registry, principal, authorization, inputs):
        validate(authorization, 'authorization')
        self.root = root
        self.registry = current_registry
        self.principal = principal
        self.authorization = deepcopy(authorization)
        self.inputs = deepcopy(inputs)

    def guard(self, operation, effect):
        auth = self.authorization
        request = {**auth['binding'], 'principal_id': self.principal, 'operation': operation}
        authorize_reuse(self.registry, request, auth['units'])
        return identity.guarded(self.registry, request, auth['binding'], effect)

    def prepare(self):
        return self.guard('context.read', self._prepare)

    def _prepare(self):
        auth = self.authorization
        require(len(self.inputs) == len(auth['units']), 'E_UNIT_SET')
        digests, paths, candidates = set(), set(), set()
        units, sources = [], []
        for ref, inputs in zip(auth['units'], self.inputs):
            require(ref['artifact_sha256'] not in digests and ref['artifact_path'] not in paths, 'E_DUPLICATE_UNIT')
            digests.add(ref['artifact_sha256']); paths.add(ref['artifact_path'])
            require(ref['scope'] == auth['scope'], 'E_CURRICULUM_SCOPE')
            require(ref['competency'] == auth['competency'], 'E_COMPETENCY_SCOPE')
            review = knowledge.prepare(self.root, inputs['assignment'], inputs['originals'], inputs['data_class'], inputs['review_authorization'])
            receipt, record = single.verify_knowledge(self.root, review, inputs['review_sha256'], inputs['data_class'], ref['artifact_sha256'])
            require(receipt['artifact_path'] == ref['artifact_path'], 'E_UNIT_BINDING')
            require(record['scope'] == ref['scope'], 'E_CURRICULUM_SCOPE')
            require((record['data_class'] == 'authorized-public') == ('public_knowledge' in ref), 'E_PUBLIC_REUSE_REQUIRED')
            candidate = (record['assignment_id'], record['subject']['candidate_id'])
            require(candidate not in candidates, 'E_CONFLICTING_REVISION')
            candidates.add(candidate)
            units.append({'reference': ref, 'validated_knowledge': record,
                          'apparent_contradictions': review['apparent_contradictions']})
            sources.extend(review['sources'])
        request = {'contract_version': VERSION, 'authorization': auth, 'units': units}
        return {**request, 'input_sha256': sha(encode(request))}, sources

    def project(self, request, draft, sources):
        validate(draft, 'draft')
        require(draft['input_sha256'] == request['input_sha256'], 'E_CURRICULUM_BINDING')
        require(set(draft['assessments']) == set(request['authorization']['objectives']), 'E_OBJECTIVE_SET')
        allowed = {u['reference']['artifact_sha256'] for u in request['units']}
        texts = list(draft['unresolved_contradictions'])
        for item in draft['assessments'].values():
            supports = item['supporting_units']
            require(set(supports) <= allowed, 'E_SUPPORT_UNIT')
            require(bool(supports) == (item['contribution'] is not None), 'E_SUPPORT_REQUIRED')
            texts.extend([item['gap'], item['contribution'] or ''])
        for text in texts:
            fields = {'text': text, 'language': '', 'qualifiers': [], 'uncertainty': None}
            require(all(permits_candidate_text(fields, source['text']) for source in sources), 'E_CURRICULUM_RETENTION')
        record = {**request, 'agent_id': 'A02', 'assessments': draft['assessments'],
                  'coverage': 'partial' if any(a['contribution'] is not None for a in draft['assessments'].values()) else 'uncovered',
                  'unresolved_contradictions': draft['unresolved_contradictions']}
        validate(record)
        return record

    def path(self, request):
        binding = self.authorization['binding']
        return f"artifacts/curriculum/curriculum-map-{VERSION}/binding-{sha(encode(binding))}/{request['input_sha256']}.json"

    def publish(self, draft):
        request, sources = self.prepare()
        record = self.project(request, draft, sources)
        return self.guard('artifact.persist', lambda: self._persist_checked(request, record))

    def _persist_checked(self, request, record):
        fresh, _ = self.prepare()
        require(fresh == request, 'E_CURRICULUM_BINDING')
        return {**single.persist(self.root, self.path(request), encode(record)), 'contract_version': VERSION}

    def verify(self, expected_digest=None):
        return self.verify_record(expected_digest)[0]

    def verify_record(self, expected_digest=None):
        """Return the receipt and record verified from the same bounded read."""
        request, sources = self.prepare()
        def read():
            encoded = single.read_published(self.root, self.path(request))
            if expected_digest is not None:
                single.validate_type(expected_digest, 'digest')
                require(sha(encoded) == expected_digest, 'E_CURRICULUM_DIGEST')
            record = decode(encoded, single.MAX_BYTES)
            validate(record)
            draft = {k: record[k] for k in ('contract_version', 'input_sha256', 'assessments', 'unresolved_contradictions')}
            require(encode(self.project(request, draft, sources)) == encoded, 'E_CURRICULUM_BINDING')
            return {**single.receipt(self.path(request), encoded), 'contract_version': VERSION}, record
        return self.guard('context.read', read)


def main(argv=None):
    parser = _SafeArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('prepare', 'publish', 'verify'))
    for arg in ('workspace-root', 'registry', 'principal', 'authorization', 'units'):
        parser.add_argument('--' + arg, required=True)
    parser.add_argument('--artifact-sha256')
    args = parser.parse_args(argv)
    try:
        runner = Curriculum(args.workspace_root, lambda: read_input(args.registry, decode), args.principal,
                            read_input(args.authorization, decode), read_input(args.units, decode))
        if args.command == 'publish':
            result = runner.publish(decode(sys.stdin.buffer.read(single.MAX_BYTES + 1), single.MAX_BYTES))
        elif args.command == 'verify':
            result = runner.verify(args.artifact_sha256)
        else:
            request, _ = runner.prepare()
            try:
                result = {'existing_curriculum': runner.verify()}
            except FileNotFoundError:
                result = request
        sys.stdout.buffer.write(encode(result) + b'\n')
    except PublicationUnverifiedError:
        return _fail('E_PUBLISH_UNVERIFIED', 'Verify before retrying.')
    except Rejected as error:
        return _fail(error.code, 'The multi-unit curriculum operation was rejected.')
    except ValidationError:
        return _fail('E_SCHEMA', 'Invalid curriculum input or artifact.')
    except OSError:
        return _fail('E_IO', 'Check authorized artifact availability.')
    except (ValueError, KeyError, TypeError, RecursionError, RuntimeError):
        return _fail('E_RUNTIME', 'Invalid operation inputs.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
