"""Deterministic boundary for native A01 extraction and raw artifact read-back."""

import sys
from pathlib import Path

from jsonschema import ValidationError
from referencing import Resource

from ..research.cli import _SafeArgumentParser, _fail
from ..research.execution import utc_now
from ..research.persistence import PublicationUnverifiedError, publish_bytes
from ..research.validation import FORMAT_CHECKER
from .acquisition import authorized_capture, bind_capture, version_disposition
from .cli import read_input
from .contract import (
    MAX_RESPONSE_BYTES, REGISTRY, ExtractionValidator, Rejected, decode, encode, identity,
    locator, permits_candidate_text, require, scope_for, sha, span, validate_type,
)
from .storage import load_sources, open_workspace_file, read_workspace

VERSION = "0.2.0"
DATA_CLASSES = ("authorized-public", "authorized-synthetic")
SCHEMA = decode(Path(__file__).with_name(f"raw-extraction-{VERSION}.schema.json").read_bytes(), 65536)
ExtractionValidator.check_schema(SCHEMA)
RAW_REGISTRY = REGISTRY.with_resource(SCHEMA["$id"], Resource.from_contents(SCHEMA))
PROPOSAL_FIELDS = ("selection", "kind", "language", "text", "qualifiers", "limitations", "uncertainty")
CAPTURE_FIELDS = ("origin", "capture_tool", "captured_at", "coverage", "representation",
                  "transformation", "retention_basis", "publisher")


def validate_raw(document, definition=None):
    ref = SCHEMA["$id"] + ("#/$defs/" + definition if definition else "")
    ExtractionValidator({"$ref": ref}, registry=RAW_REGISTRY, format_checker=FORMAT_CHECKER).validate(document)


def prepare(root, assignment, originals, data_class):
    require(data_class in DATA_CLASSES, "E_DATA_CLASS")
    rows, bindings = load_sources(root, assignment, originals)
    selections = assignment["sources"]
    policy = assignment["policy"]
    limits = policy["limits"]
    scope = scope_for(assignment)
    require(scope["scope"].strip() and scope["learning_objective"].strip()
            and all(value.strip() for value in scope["constraints"]), "E_SCOPE")
    require("continuation" not in assignment and policy["evidence_retention"] == "durable-reference-only"
            and all("evidence_ref" in selection for selection in selections), "E_NATIVE_POLICY")
    require(len(selections) <= limits["acquisition_attempts"], "E_ACQUISITION_LIMIT")
    remaining = min(limits["observed_bytes"], limits["evidence_view_bytes"])
    now = utc_now()
    sources = []
    for index, (selection, row) in enumerate(zip(selections, rows)):
        ref = selection["evidence_ref"]
        data = read_workspace(root, ref["path"], remaining * 6 + 16384)
        capture = authorized_capture(data, ref, row["source_id"], remaining)
        observation, text = bind_capture(index, selection, row, "authorized-evidence", capture,
                                         remaining, now, recovered_at=now)
        comparison, pin_issue = version_disposition(observation, row["content_version"], selection.get("pin"))
        require(pin_issue is None, "E_VERSION_PIN")
        remaining -= observation["representation_bytes"]
        source = {
            "selection": selection, "representation_sha256": observation["representation_sha256"],
            "code_points": observation["code_points"], "version_comparison": comparison,
            **{key: capture[key] for key in CAPTURE_FIELDS},
        }
        sources.append({"source": source, "text": text})
    request = {
        "contract_version": VERSION, "data_class": data_class, "assignment_id": assignment["assignment_id"],
        "assignment_sha256": sha(encode(assignment)), "original_assignments": bindings,
        "scope": scope, "allowed_unit_kinds": policy["allowed_unit_kinds"], "limits": limits,
        "sources": sources,
    }
    return {**request, "input_sha256": sha(encode(request))}


def bind_quote(text, quote, maximum):
    encoded = quote.encode("utf-8")
    require(len(encoded) <= maximum, "E_EXCERPT_LIMIT")
    start = text.find(quote)
    require(start >= 0 and text.find(quote, start + 1) == -1, "E_EVIDENCE_QUOTE")
    return {"locator": locator(start, start + len(quote)), "span_sha256": sha(encoded)}


def project(request, draft):
    validate_raw(draft, "draft")
    require(draft["input_sha256"] == request["input_sha256"], "E_INPUT_BINDING")
    limits = request["limits"]
    require(len(draft["candidates"]) <= limits["accepted_units"], "E_CANDIDATE_LIMIT")
    sources = [entry["source"] for entry in request["sources"]]
    candidates = []
    for proposal in draft["candidates"]:
        index = proposal["selection"]
        require(index < len(sources) and proposal["kind"] in request["allowed_unit_kinds"]
                and all(q["text"].strip() for q in proposal["qualifiers"]), "E_CANDIDATE")
        text = request["sources"][index]["text"]
        quotes = proposal["evidence_quotes"]
        require(len(quotes) <= limits["spans_per_unit"], "E_EXCERPT_LIMIT")
        evidence = sorted((bind_quote(text, quote, limits["excerpt_bytes"]) for quote in quotes),
                          key=lambda proof: (proof["locator"]["start"], proof["locator"]["end"]))
        source = sources[index]
        source_id = source["selection"]["source_id"]
        # Exact-statement identity groups revisions of the same scoped proposition.
        candidate_id = identity("raw-candidate-0.2.0", [
            request["assignment_id"], request["scope"], source_id,
            proposal["kind"], proposal["language"].lower(), proposal["text"],
        ])
        content = {
            **{key: proposal[key] for key in PROPOSAL_FIELDS}, "candidate_id": candidate_id,
            "source_id": source_id, "source_sha256": source["representation_sha256"],
            "evidence": evidence, "validation_status": "unvalidated",
        }
        candidates.append({**content, "revision_id": identity(
            "raw-revision-0.2.0", [request["input_sha256"], content], normalize=False,
        )})
    ids = [candidate["candidate_id"] for candidate in candidates]
    require(len(set(ids)) == len(ids), "E_DUPLICATE_CANDIDATE")

    contradictions = []
    pairs = set()
    for flag in draft["apparent_contradictions"]:
        left, right = flag["left"], flag["right"]
        require(left < len(ids) and right < len(ids) and left != right, "E_CONTRADICTION")
        pair = min(left, right), max(left, right)
        require(pair not in pairs, "E_CONTRADICTION")
        pairs.add(pair)
        contradictions.append({"left": ids[pair[0]], "right": ids[pair[1]], "reason": flag["reason"]})

    # Check material that will persist, including qualifiers combined with the statement.
    paraphrases = [
        {**candidate, "qualifiers": [
            *candidate["qualifiers"], *({"text": note} for note in candidate["limitations"]),
        ]} for candidate in candidates
    ]
    paraphrases.extend(
        {"text": note, "qualifiers": [], "uncertainty": None, "language": ""}
        for note in [*draft["coverage_gaps"], *(flag["reason"] for flag in contradictions)]
    )
    for entry in request["sources"]:
        require(all(permits_candidate_text(candidate, entry["text"]) for candidate in paraphrases),
                "E_RETENTION")

    covered = {candidate["selection"] for candidate in candidates}
    uncovered = sorted(set(range(len(sources))) - covered)
    gaps = draft["coverage_gaps"]
    partial = bool(uncovered or gaps or any(source["coverage"] != "full" for source in sources))
    return {
        "contract_version": VERSION, "assignment_id": request["assignment_id"], "scope": request["scope"],
        "input_sha256": request["input_sha256"], "sources": sources, "candidates": candidates,
        "apparent_contradictions": contradictions, "coverage_gaps": gaps, "uncovered_selections": uncovered,
        "outcome": ("partial" if partial else "ready") if candidates else "empty",
    }


def artifact_path(assignment_id, digest):
    validate_type(assignment_id, "assignmentId")
    validate_type(digest, "digest")
    return f"artifacts/extraction/raw-{VERSION}/assignment-{assignment_id}/{digest}.json"


def handoff(batch, digest):
    return {
        "contract_version": VERSION, "assignment_id": batch["assignment_id"], "scope": batch["scope"],
        "artifact_path": artifact_path(batch["assignment_id"], digest), "artifact_sha256": digest,
        "outcome": batch["outcome"], "candidate_count": len(batch["candidates"]),
    }


def publish(root, request, draft):
    batch = project(request, draft)
    validate_raw(batch)
    encoded = encode(batch)
    require(len(encoded) <= request["limits"]["artifact_bytes"], "E_ARTIFACT_LIMIT")
    result = handoff(batch, sha(encoded))
    path = result["artifact_path"]
    try:
        publish_bytes(root, path, encoded)
    except FileExistsError:
        # Reconcile a repeat or a concurrent write at the content-addressed destination.
        with open_workspace_file(root, path, sync=True) as stream:
            require(stream.read(len(encoded) + 1) == encoded, "E_ARTIFACT_COLLISION")
    return result


def load_verified_batch(root, request, digest):
    """Read the exact batch and revalidate it against a trusted prepared request."""
    path = artifact_path(request["assignment_id"], digest)
    maximum = request["limits"]["artifact_bytes"]
    encoded = read_workspace(root, path, maximum)
    require(sha(encoded) == digest, "E_ARTIFACT_DIGEST")
    batch = decode(encoded, maximum)
    validate_raw(batch)
    require(batch["input_sha256"] == request["input_sha256"], "E_INPUT_BINDING")
    ids = {candidate["candidate_id"]: index for index, candidate in enumerate(batch["candidates"])}
    proposals = []
    for candidate in batch["candidates"]:
        index = candidate["selection"]
        require(index < len(request["sources"]), "E_CANDIDATE")
        text = request["sources"][index]["text"]
        quotes = []
        for proof in candidate["evidence"]:
            quote = span(text, proof["locator"])
            require(sha(quote.encode("utf-8")) == proof["span_sha256"], "E_EVIDENCE_DIGEST")
            quotes.append(quote)
        proposals.append({**{key: candidate[key] for key in PROPOSAL_FIELDS}, "evidence_quotes": quotes})
    flags = []
    for flag in batch["apparent_contradictions"]:
        require(flag["left"] in ids and flag["right"] in ids, "E_CONTRADICTION")
        flags.append({"left": ids[flag["left"]], "right": ids[flag["right"]], "reason": flag["reason"]})
    draft = {
        "contract_version": VERSION, "input_sha256": request["input_sha256"], "candidates": proposals,
        "coverage_gaps": batch["coverage_gaps"], "apparent_contradictions": flags,
    }
    require(encode(project(request, draft)) == encoded, "E_ARTIFACT_BINDING")
    return batch


def verify(root, request, digest):
    return handoff(load_verified_batch(root, request, digest), digest)


def main(argv=None):
    parser = _SafeArgumentParser(prog="python -m contracts.extraction.raw", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "publish", "verify"):
        command = commands.add_parser(name)
        command.add_argument("--workspace-root", required=True)
        command.add_argument("--assignment", required=True)
        command.add_argument("--originals", required=True)
        command.add_argument("--data-class", choices=DATA_CLASSES, required=True)
        if name == "verify":
            command.add_argument("--artifact-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        request = prepare(args.workspace_root, read_input(args.assignment, decode),
                          read_input(args.originals, decode), args.data_class)
        result = request
        if args.command == "publish":
            draft = decode(sys.stdin.buffer.read(MAX_RESPONSE_BYTES + 1), MAX_RESPONSE_BYTES)
            result = publish(args.workspace_root, request, draft)
        elif args.command == "verify":
            result = verify(args.workspace_root, request, args.artifact_sha256)
        sys.stdout.buffer.write(encode(result) + b"\n")
    except PublicationUnverifiedError:
        return _fail("E_PUBLISH_UNVERIFIED", "Reconcile the raw artifact before repeating publication.")
    except Rejected as error:
        return _fail(error.code, "The raw extraction contract rejected this operation.")
    except ValidationError:
        return _fail("E_SCHEMA", "An input or result failed schema or domain validation.")
    except OSError:
        return _fail("E_IO", "Check authorized workspace access and filesystem support.")
    except (ValueError, KeyError, TypeError, RecursionError, RuntimeError):
        return _fail("E_RUNTIME", "The operation could not complete within the raw extraction contract.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
