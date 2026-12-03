"""Publish one approved A02 unit and verify one bounded native curriculum map."""

import sys
from pathlib import Path

from jsonschema import ValidationError
from referencing import Resource

from ..extraction import raw
from ..extraction.cli import read_input
from ..extraction.contract import (
    MAX_RESPONSE_BYTES, ExtractionValidator, Rejected, decode, encode, permits_candidate_text,
    require, sha, validate_type,
)
from ..extraction.storage import open_workspace_file
from ..research.cli import _SafeArgumentParser, _fail
from ..research.persistence import PublicationUnverifiedError, publish_bytes
from ..research.validation import FORMAT_CHECKER
from ..review import knowledge

VERSION = "0.1.0"
MAX_BYTES = 131072
VALIDATED = "validated-knowledge"
CURRICULUM = "curriculum-map"
SCHEMAS = {
    name: decode(Path(__file__).with_name(f"{name}-{VERSION}.schema.json").read_bytes(), MAX_BYTES)
    for name in (VALIDATED, CURRICULUM)
}
REGISTRY = knowledge.REGISTRY.with_resources(
    (schema["$id"], Resource.from_contents(schema)) for schema in SCHEMAS.values()
)
for schema in SCHEMAS.values():
    ExtractionValidator.check_schema(schema)


def validate(document, name, definition=None):
    ref = SCHEMAS[name]["$id"] + ("#/$defs/" + definition if definition else "")
    ExtractionValidator({"$ref": ref}, registry=REGISTRY, format_checker=FORMAT_CHECKER).validate(document)


def artifact_path(name, assignment_id, key):
    validate_type(assignment_id, "assignmentId")
    validate_type(key, "digest")
    return f"artifacts/curriculum/{name}-{VERSION}/assignment-{assignment_id}/{key}.json"


def receipt(path, encoded):
    return {"contract_version": VERSION, "artifact_path": path, "artifact_sha256": sha(encoded)}


def persist(root, path, encoded):
    require(len(encoded) <= MAX_BYTES, "E_ARTIFACT_LIMIT")
    try:
        publish_bytes(root, path, encoded)
    except FileExistsError:
        with open_workspace_file(root, path, sync=True) as stream:
            require(stream.read(len(encoded) + 1) == encoded, "E_PUBLICATION_COLLISION")
    return receipt(path, encoded)


def read_published(root, path):
    with open_workspace_file(root, path, sync=True) as stream:
        encoded = stream.read(MAX_BYTES + 1)
        require(len(encoded) <= MAX_BYTES, "E_ARTIFACT_LIMIT")
    return encoded


def approved_projection(root, review_request, review_digest, data_class):
    require(data_class in raw.DATA_CLASSES, "E_DATA_CLASS")
    validate_type(review_digest, "digest")
    reference, review = knowledge.load_verified(root, review_request, review_digest)
    require(review["disposition"] == "approved", "E_APPROVED_REVIEW_REQUIRED")
    record = {
        "contract_version": VERSION,
        "agent_id": "A02",
        "assignment_id": review["assignment_id"],
        "data_class": data_class,
        "scope": review_request["scope"],
        "subject": review["subject"],
        "raw_candidate": review_request["candidate"],
        "raw_coverage_gaps": review_request["coverage_gaps"],
        "technical_evidence": review["technical"]["evidence"],
        "review": {
            **{key: reference[key] for key in ("contract_version", "review_path", "review_sha256",
                                                "input_sha256", "disposition")},
            **{key: review[key] for key in ("as_of", "risk")},
        },
    }
    validate(record, VALIDATED)
    path = artifact_path(VALIDATED, record["assignment_id"], review_digest)
    return path, record


def publish_knowledge(root, review_request, review_digest, data_class):
    path, record = approved_projection(root, review_request, review_digest, data_class)
    return persist(root, path, encode(record))


def verify_knowledge(root, review_request, review_digest, data_class, expected_digest=None):
    path, record = approved_projection(root, review_request, review_digest, data_class)
    encoded = read_published(root, path)
    if expected_digest is not None:
        validate_type(expected_digest, "digest")
        require(sha(encoded) == expected_digest, "E_VALIDATED_DIGEST")
    require(encode(record) == encoded, "E_VALIDATED_BINDING")
    return receipt(path, encoded), record


def prepare(root, review_request, review_digest, data_class, authorization):
    validate(authorization, CURRICULUM, "authorization")
    reference, validated = verify_knowledge(root, review_request, review_digest, data_class,
                                            authorization["validated_sha256"])
    require(authorization["scope"] == validated["scope"], "E_CURRICULUM_SCOPE")
    request = {
        "contract_version": VERSION, "authorization": authorization,
        "validated_path": reference["artifact_path"], "validated_knowledge": validated,
    }
    return {**request, "input_sha256": sha(encode(request))}


def project(request, draft, sources):
    validate(draft, CURRICULUM, "draft")
    require(draft["input_sha256"] == request["input_sha256"], "E_CURRICULUM_BINDING")
    assessments = draft["assessments"]
    require(set(assessments) == set(request["authorization"]["objectives"]), "E_OBJECTIVE_SET")
    for item in assessments.values():
        fields = {"text": item["gap"], "language": "", "qualifiers": [], "uncertainty": item["contribution"]}
        require(all(permits_candidate_text(fields, entry["text"]) for entry in sources),
                "E_CURRICULUM_RETENTION")
    record = {
        **{key: request[key] for key in ("contract_version", "input_sha256", "authorization", "validated_path")},
        "agent_id": "A02",
        "raw_coverage_gaps": request["validated_knowledge"]["raw_coverage_gaps"],
        "coverage": "partial" if any(item["contribution"] is not None for item in assessments.values()) else "uncovered",
        "assessments": assessments,
    }
    validate(record, CURRICULUM)
    return record


def curriculum_path(request):
    return artifact_path(CURRICULUM, request["validated_knowledge"]["assignment_id"], request["input_sha256"])


def verify_curriculum(root, request, sources, expected_digest=None):
    path = curriculum_path(request)
    encoded = read_published(root, path)
    if expected_digest is not None:
        validate_type(expected_digest, "digest")
        require(sha(encoded) == expected_digest, "E_CURRICULUM_DIGEST")
    record = decode(encoded, MAX_BYTES)
    validate(record, CURRICULUM)
    draft = {key: record[key] for key in ("contract_version", "input_sha256", "assessments")}
    require(encode(project(request, draft, sources)) == encoded, "E_CURRICULUM_BINDING")
    return receipt(path, encoded)


def main(argv=None):
    parser = _SafeArgumentParser(prog="python -m contracts.curriculum.publication", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("publish-knowledge", "verify-knowledge", "prepare", "publish", "verify"):
        command = commands.add_parser(name)
        command.add_argument("--workspace-root", required=True)
        command.add_argument("--assignment", required=True)
        command.add_argument("--originals", required=True)
        command.add_argument("--data-class", choices=raw.DATA_CLASSES, required=True)
        command.add_argument("--review-authorization", required=True)
        command.add_argument("--review-sha256", required=True)
        if name in ("prepare", "publish", "verify"):
            command.add_argument("--curriculum-authorization", required=True)
        if name in ("verify-knowledge", "verify"):
            command.add_argument("--artifact-sha256")
    args = parser.parse_args(argv)
    try:
        root = args.workspace_root
        review_args = (
            knowledge.prepare(root, read_input(args.assignment, decode), read_input(args.originals, decode),
                              args.data_class, read_input(args.review_authorization, decode)),
            args.review_sha256, args.data_class,
        )
        if args.command == "publish-knowledge":
            result = publish_knowledge(root, *review_args)
        elif args.command == "verify-knowledge":
            result, _ = verify_knowledge(root, *review_args, expected_digest=args.artifact_sha256)
        else:
            request = prepare(root, *review_args, read_input(args.curriculum_authorization, decode))
            sources = review_args[0]["sources"]
            if args.command == "publish":
                draft = decode(sys.stdin.buffer.read(MAX_RESPONSE_BYTES + 1), MAX_RESPONSE_BYTES)
                result = persist(root, curriculum_path(request), encode(project(request, draft, sources)))
            elif args.command == "verify":
                result = verify_curriculum(root, request, sources, args.artifact_sha256)
            else:
                try:
                    result = {"existing_curriculum": verify_curriculum(root, request, sources)}
                except FileNotFoundError:
                    result = request
        sys.stdout.buffer.write(encode(result) + b"\n")
    except PublicationUnverifiedError:
        return _fail("E_PUBLISH_UNVERIFIED", "Verify the same artifact before retrying.")
    except FileExistsError:
        return _fail("E_COLLISION", "The artifact destination has a collision or a case alias.")
    except Rejected as error:
        return _fail(error.code, "The A02 publication contract rejected this operation.")
    except ValidationError:
        return _fail("E_SCHEMA", "An input or result failed schema validation.")
    except OSError:
        return _fail("E_IO", "Check authorized artifact availability and filesystem support.")
    except (ValueError, KeyError, TypeError, RecursionError, RuntimeError):
        return _fail("E_RUNTIME", "The operation could not complete within the A02 contract.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
