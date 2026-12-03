"""Deterministic A02 boundary for one native knowledge review."""

import sys
from pathlib import Path

from jsonschema import ValidationError
from referencing import Resource

from ..extraction import raw
from ..extraction.cli import read_input
from ..extraction.contract import (
    MAX_RESPONSE_BYTES, ExtractionValidator, Rejected, decode, encode, permits_candidate_text,
    require, sha, span, validate_type,
)
from ..extraction.storage import open_workspace_file, read_workspace
from ..research.cli import _SafeArgumentParser, _fail
from ..research.persistence import PublicationUnverifiedError, publish_bytes
from ..research.validation import FORMAT_CHECKER

VERSION = "0.1.0"
MAX_REVIEW_BYTES = 65536
SCHEMA = decode(Path(__file__).with_name(f"knowledge-review-{VERSION}.schema.json").read_bytes(), 65536)
ExtractionValidator.check_schema(SCHEMA)
REGISTRY = raw.RAW_REGISTRY.with_resource(SCHEMA["$id"], Resource.from_contents(SCHEMA))
TECHNICAL_CHECKS = ("status", "currency", "applicability", "material_qualifiers", "contradictions")
TARGET_FIELDS = ("artifact_sha256", "candidate_id", "revision_id")


def validate_review(document, definition=None):
    ref = SCHEMA["$id"] + ("#/$defs/" + definition if definition else "")
    ExtractionValidator({"$ref": ref}, registry=REGISTRY, format_checker=FORMAT_CHECKER).validate(document)


def prepare(root, assignment, originals, data_class, authorization):
    validate_review(authorization, "authorization")
    inputs = raw.prepare(root, assignment, originals, data_class)
    digest = authorization["artifact_sha256"]
    batch = raw.load_verified_batch(root, inputs, digest)
    indexed = {candidate["candidate_id"]: candidate for candidate in batch["candidates"]}
    candidate_id = authorization["candidate_id"]
    require(candidate_id in indexed, "E_REVIEW_CANDIDATE")
    candidate = indexed[candidate_id]
    require(candidate["revision_id"] == authorization["revision_id"], "E_REVIEW_REVISION")

    subject = {
        "raw_contract_version": raw.VERSION, "artifact_path": raw.artifact_path(batch["assignment_id"], digest),
        **{key: authorization[key] for key in TARGET_FIELDS},
        "source_id": candidate["source_id"], "source_sha256": candidate["source_sha256"],
        "evidence": candidate["evidence"],
    }
    source_text = inputs["sources"][candidate["selection"]]["text"]
    flags = [flag for flag in batch["apparent_contradictions"] if candidate_id in (flag["left"], flag["right"])]
    competing_ids = {flag["right"] if flag["left"] == candidate_id else flag["left"] for flag in flags}
    assessment_targets = [
        f"/candidate/{field}/{index}"
        for field in ("qualifiers", "limitations")
        for index in range(len(candidate[field]))
    ]
    if candidate["uncertainty"] is not None:
        assessment_targets.append("/candidate/uncertainty")
    assessment_targets.extend(f"/apparent_contradictions/{index}" for index in range(len(flags)))
    request = {
        "contract_version": VERSION, "assignment_id": batch["assignment_id"], "scope": batch["scope"],
        "subject": subject, "as_of": authorization["as_of"], "risk": authorization["risk"],
        "candidate": candidate, "evidence_passages": [span(source_text, ref["locator"]) for ref in subject["evidence"]],
        "sources": inputs["sources"], "coverage_gaps": batch["coverage_gaps"], "apparent_contradictions": flags,
        "competing_candidates": [indexed[key] for key in sorted(competing_ids)],
        "assessment_targets": assessment_targets,
        "excerpt_bytes": inputs["limits"]["excerpt_bytes"], "raw_input_sha256": inputs["input_sha256"],
    }
    return {**request, "input_sha256": sha(encode(request))}


def project(request, draft):
    validate_review(draft, "draft")
    require(draft["input_sha256"] == request["input_sha256"], "E_REVIEW_BINDING")
    assessments = draft["field_assessments"]
    require(set(assessments) == set(request["assessment_targets"]), "E_FIELD_COVERAGE")
    fidelity = draft["fidelity"]
    technical = {key: value for key, value in draft["technical"].items() if key != "evidence_quotes"}
    evidence = []
    for citation in draft["technical"]["evidence_quotes"]:
        index = citation["selection"]
        require(index < len(request["sources"]), "E_TECHNICAL_SOURCE")
        entry = request["sources"][index]
        source = entry["source"]
        evidence.append({
            "selection": index, "source_id": source["selection"]["source_id"],
            "source_sha256": source["representation_sha256"],
            **raw.bind_quote(entry["text"], citation["quote"], request["excerpt_bytes"]),
        })
    # Keep quote order so field assessments address the same passages during replay.
    technical["evidence"] = evidence

    disposition = draft["disposition"]
    checks = [fidelity["status"], *(technical[key] for key in TECHNICAL_CHECKS)]
    for assessment in assessments.values():
        indexes = assessment["evidence_indexes"]
        statuses = (assessment["fidelity"], assessment["technical"])
        require(all(index < len(evidence) for index in indexes)
                and (indexes or statuses == ("insufficient", "insufficient")), "E_FIELD_EVIDENCE")
        checks.extend(statuses)
    risk_block = request["risk"] != "standard" or technical["additional_verification_needed"]
    if disposition == "approved":
        require(not risk_block, "E_ADDITIONAL_VERIFICATION")
        require(all(check == "supported" for check in checks) and evidence, "E_APPROVAL_EVIDENCE")
    elif disposition in ("correction_required", "rejected"):
        require("unsupported" in checks, "E_ADVERSE_DISPOSITION")
    else:
        require("insufficient" in checks or risk_block, "E_DISPUTED_DISPOSITION")

    rationales = {"text": draft["decision_reason"], "language": "", "uncertainty": technical["rationale"],
                  "qualifiers": [{"text": fidelity["rationale"]},
                                 *({"text": assessments[key]["rationale"]}
                                   for key in request["assessment_targets"])]}
    require(all(permits_candidate_text(rationales, entry["text"]) for entry in request["sources"]),
            "E_REVIEW_RETENTION")
    record = {
        **{key: request[key] for key in ("contract_version", "input_sha256", "assignment_id",
                                         "subject", "as_of", "risk")},
        "agent_id": "A02", "fidelity": fidelity, "technical": technical, "field_assessments": assessments,
        "disposition": disposition, "decision_reason": draft["decision_reason"],
    }
    validate_review(record)
    return record


def artifact_path(request):
    assignment_id = request["assignment_id"]
    digest = request["input_sha256"]
    validate_type(assignment_id, "assignmentId")
    validate_type(digest, "digest")
    return f"artifacts/review/knowledge-{VERSION}/assignment-{assignment_id}/{digest}.json"


def receipt(request, record, encoded):
    return {
        "contract_version": VERSION, "review_path": artifact_path(request), "review_sha256": sha(encoded),
        "assignment_id": record["assignment_id"], "input_sha256": record["input_sha256"],
        "disposition": record["disposition"], "subject": record["subject"],
    }


def publish(root, request, draft):
    record = project(request, draft)
    encoded = encode(record)
    require(len(encoded) <= MAX_REVIEW_BYTES, "E_REVIEW_LIMIT")
    path = artifact_path(request)
    try:
        publish_bytes(root, path, encoded)
    except FileExistsError:
        # A concurrent replay can only reconcile identical decisions for this exact review request.
        with open_workspace_file(root, path, sync=True) as stream:
            require(stream.read(len(encoded) + 1) == encoded, "E_REVIEW_COLLISION")
    return receipt(request, record, encoded)


def load_verified(root, request, expected_digest=None):
    """Reconstruct the exact stored review and return its receipt and record."""
    if expected_digest is not None:
        validate_type(expected_digest, "digest")
    encoded = read_workspace(root, artifact_path(request), MAX_REVIEW_BYTES)
    require(expected_digest is None or sha(encoded) == expected_digest, "E_REVIEW_DIGEST")
    record = decode(encoded, MAX_REVIEW_BYTES)
    validate_review(record)
    require(record["input_sha256"] == request["input_sha256"] and record["subject"] == request["subject"],
            "E_REVIEW_BINDING")
    quotes = []
    for ref in record["technical"]["evidence"]:
        index = ref["selection"]
        require(index < len(request["sources"]), "E_TECHNICAL_SOURCE")
        quote = span(request["sources"][index]["text"], ref["locator"])
        require(sha(quote.encode("utf-8")) == ref["span_sha256"], "E_EVIDENCE_DIGEST")
        quotes.append({"selection": index, "quote": quote})
    draft = {key: record[key] for key in (
        "contract_version", "input_sha256", "fidelity", "disposition", "decision_reason", "field_assessments",
    )}
    draft["technical"] = {key: value for key, value in record["technical"].items() if key != "evidence"}
    draft["technical"]["evidence_quotes"] = quotes
    require(encode(project(request, draft)) == encoded, "E_REVIEW_BINDING")
    return receipt(request, record, encoded), record


def verify(root, request, expected_digest=None):
    return load_verified(root, request, expected_digest)[0]


def main(argv=None):
    parser = _SafeArgumentParser(prog="python -m contracts.review.knowledge", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "publish", "verify"):
        command = commands.add_parser(name)
        command.add_argument("--workspace-root", required=True)
        command.add_argument("--assignment", required=True)
        command.add_argument("--originals", required=True)
        command.add_argument("--data-class", choices=raw.DATA_CLASSES, required=True)
        command.add_argument("--authorization", required=True)
        if name == "verify":
            command.add_argument("--review-sha256")
    args = parser.parse_args(argv)
    try:
        request = prepare(args.workspace_root, read_input(args.assignment, decode), read_input(args.originals, decode),
                          args.data_class, read_input(args.authorization, decode))
        if args.command == "verify":
            result = verify(args.workspace_root, request, args.review_sha256)
        elif args.command == "publish":
            result = publish(args.workspace_root, request, decode(
                sys.stdin.buffer.read(MAX_RESPONSE_BYTES + 1), MAX_RESPONSE_BYTES,
            ))
        else:
            # Read-back recovery precedes another native turn on a repeated delivery.
            try:
                result = {"existing_review": verify(args.workspace_root, request)}
            except FileNotFoundError:
                result = request
        sys.stdout.buffer.write(encode(result) + b"\n")
    except PublicationUnverifiedError:
        return _fail("E_PUBLISH_UNVERIFIED", "Reconcile the same review before retrying.")
    except Rejected as error:
        return _fail(error.code, "The review contract rejected this operation.")
    except ValidationError:
        return _fail("E_SCHEMA", "An input or result failed schema or domain validation.")
    except OSError:
        return _fail("E_IO", "Check authorized workspace access and filesystem support.")
    except (ValueError, KeyError, TypeError, RecursionError, RuntimeError):
        return _fail("E_RUNTIME", "The operation could not complete within the review contract.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
