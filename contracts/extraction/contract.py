"""Extraction Contract 0.1.0, deterministic identity and operation gates."""

import hashlib
import json
import re
import unicodedata
from pathlib import Path

from jsonschema import Draft202012Validator, validators
from referencing import Registry, Resource

from ..research.cli import _InputError, _invalid_constant, _unique_object
from ..research.validation import FORMAT_CHECKER, timestamp

VERSION = "0.1.0"
DEFAULT_LIMITS = {
    "sources": 3, "observed_bytes": 250000, "acquisition_attempts": 4,
    "accepted_units": 30, "spans_per_unit": 3, "excerpt_bytes": 2000,
    "retained_bytes": 60000, "evidence_view_bytes": 24000, "initial_calls": 16,
    "retries_per_operation": 1, "total_retries": 4, "total_calls": 20,
    "artifact_bytes": 524288, "target_seconds": 120, "additional_expenditure": 0,
}
KINDS = ("claim", "concept", "definition", "relationship", "procedure", "example")
EXTRACT = "extract-content"
VERIFY = "verify-extraction-fidelity"
COMPARE = "flag-potential-conflicts"
FIDELITY = "source-fidelity-v1"
EXCLUSION = "scope-exclusion-v1"
CONFLICT_CRITERIA = "potential-conflict-v1"
OPERATIONS = (EXTRACT, VERIFY, COMPARE)
CANDIDATE_FIELDS = ("kind", "language", "text", "qualifiers", "evidence_handles", "uncertainty")
MAX_RESPONSE_BYTES = 65536
MAX_CATALOG_BYTES = 2097152
SCHEMAS = {}
for path in sorted(Path(__file__).parent.glob("*-0.1.0.schema.json")):
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    SCHEMAS[path.name.removesuffix("-0.1.0.schema.json")] = schema
INTEGER_TYPES = Draft202012Validator.TYPE_CHECKER.redefine("integer", lambda _, value: type(value) is int)
ExtractionValidator = validators.extend(Draft202012Validator, type_checker=INTEGER_TYPES)
REGISTRY = Registry().with_resources(
    (schema["$id"], Resource.from_contents(schema)) for schema in SCHEMAS.values()
)


class Rejected(ValueError):
    """Controlled error. Its code may be reported outside the execution."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def require(condition, code="E_CONTRACT"):
    if not condition:
        raise Rejected(code)


def validate(document, name, definition=None):
    schema = SCHEMAS[name]
    if definition is not None:
        schema = {"$ref": schema["$id"] + "#/$defs/" + definition}
    ExtractionValidator(schema, registry=REGISTRY, format_checker=FORMAT_CHECKER).validate(document)


def validate_type(document, definition):
    validate(document, "extraction-types", definition)


def encode(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def decode(data, maximum):
    require(isinstance(data, bytes) and len(data) <= maximum, "E_JSON_SIZE")
    try:
        result = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object,
                            parse_constant=_invalid_constant)
        encode(result)  # Reject unpaired surrogates and numeric overflow.
        return result
    except (ValueError, RecursionError, _InputError):
        raise Rejected("E_JSON") from None


def sha(data):
    return hashlib.sha256(data).hexdigest()


def nfc(text):
    return unicodedata.normalize("NFC", text)


def canonical_fields(value):
    if isinstance(value, str):
        return nfc(value)
    if isinstance(value, (list, tuple)):
        return [canonical_fields(item) for item in value]
    if isinstance(value, dict):
        fields = {}
        for key, item in value.items():
            normalized = nfc(key)
            require(normalized not in fields, "E_CANONICAL_KEY")
            fields[normalized] = canonical_fields(item)
        return fields
    require(value is None or type(value) in (bool, int), "E_CANONICAL_TYPE")
    return value


def identity_bytes(domain, fields, *, normalize=True):
    """Domain and profile are part of the preimage. Capture bytes always stay exact."""
    return encode(["atlas-extraction-identity-v1", domain,
                   canonical_fields(fields) if normalize else fields])


def identity(domain, fields, *, normalize=True):
    return sha(identity_bytes(domain, fields, normalize=normalize))


def validate_assignment(assignment):
    validate(assignment, "extraction-assignment")
    encode(assignment)
    sources = assignment["sources"]
    policy = assignment["policy"]
    limits = policy["limits"]
    require(len(sources) <= limits["sources"] and limits["initial_calls"] <= limits["total_calls"],
            "E_LIMITS")
    occurrences = {(s["catalog_sha256"], s["discovery_execution_id"], s["source_id"]) for s in sources}
    require(len(occurrences) == len(sources), "E_DUPLICATE_SELECTION")
    for item in sources:
        require(("pin" in item) == (policy["version_mode"] == "pinned"), "E_POLICY")
        if "evidence_ref" in item:
            require("authorized-evidence" in policy["allowed_acquisition_methods"], "E_POLICY")
            check_path(item["evidence_ref"]["path"])
        if (policy["evidence_retention"] == "durable-reference-only"
                or "public-fetch" not in policy["allowed_acquisition_methods"]):
            require("evidence_ref" in item, "E_POLICY")
        check_path(item["catalog_path"])


def check_path(path):
    validate_type(path, "path")
    require(re.fullmatch(r"[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*", path) is not None and
            not {".", ".."} & set(path.split("/")), "E_PATH")


def artifact_path(assignment_id, execution_id):
    validate_type(assignment_id, "assignmentId")
    validate_type(execution_id, "uuid")
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", assignment_id) is not None
            and len(execution_id) == 36, "E_PATH")
    return f"artifacts/extraction/assignment-{assignment_id}/{execution_id}.json"


def locator(start, end):
    return {"profile": "unicode-code-point-v1", "start": start, "end": end}


def span(text, location):
    validate_type(location, "locator")
    start, end = location["start"], location["end"]
    require(0 <= start < end <= len(text), "E_LOCATOR")
    return text[start:end]


def evidence_id(observation_id, location):
    return identity("evidence-handle", [observation_id, location])


def observation_id(record):
    return identity("observation", {key: value for key, value in record.items() if key != "id"},
                    normalize=False)


def revision_id(candidate, observation, context_sha256):
    return identity("candidate-revision", [observation, context_sha256, candidate], normalize=False)


def unit_occurrence(execution_id, revision):
    return identity("unit-occurrence", [execution_id, revision])


def duplicate_preimage(candidate, source, observation, locations):
    qualifiers = sorted((canonical_fields(item) for item in candidate["qualifiers"]), key=encode)
    locations = sorted({(loc["profile"], loc["start"], loc["end"]) for loc in locations})
    versions = observation["versions"]
    return identity_bytes("exact-unit", {
        "source_id": source, "versions": versions, "representation": observation["representation"],
        "transformation": observation["transformation"],
        "representation_sha256": observation["representation_sha256"],
        "locators": locations, "kind": candidate["kind"], "language": candidate["language"].lower(),
        "text": candidate["text"], "qualifiers": qualifiers,
    })


def scope_for(assignment):
    return {key: assignment[key] for key in ("learning_objective", "scope", "constraints")}


def candidate_from(unit):
    return {key: unit[key] for key in CANDIDATE_FIELDS}


def verification_binding(execution_id, sequence, scope, revision, view_sha256, criteria):
    # The revision commits to the exact candidate and view; the rest commits to
    # all remaining fields of this operation and to the reserved dispatch.
    return identity("verification-authorization", [
        execution_id, sequence, VERIFY, VERSION, scope, revision, view_sha256, criteria,
    ], normalize=False)


def bind_verification(request, execution_id, sequence):
    return {**request, "execution_id": execution_id, "sequence": sequence,
            "binding": verification_binding(execution_id, sequence, request["scope"], request["revision"],
                                            sha(encode(request["view"])), request["criteria"])}


def verification_request(scope, candidate, view, criteria):
    return {"operation": VERIFY, "version": VERSION, "scope": scope, "candidate": candidate,
            "view": view, "criteria": criteria,
            "revision": revision_id(candidate, view["observation_id"], sha(encode(view)))}


def exclusion_candidate(view):
    core = view["core"]
    first = next(item["id"] for item in view["handles"] if
                 core["start"] <= item["locator"]["start"] < item["locator"]["end"] <= core["end"])
    return {"kind": "claim", "language": "en",
            "text": "The supplied units account for the material relevant to this scope in the primary window.",
            "qualifiers": [], "uncertainty": None, "evidence_handles": [first]}


def coverage_request(scope, view, candidates):
    covered = sorted({handle for candidate in candidates for handle in candidate["evidence_handles"]})
    coverage_view = {**view, "covered_handles": covered, "coverage_units": candidates}
    return verification_request(scope, exclusion_candidate(coverage_view), coverage_view, EXCLUSION)


def uncovered_handles(view, covered):
    core = view["core"]
    return [item["id"] for item in view["handles"] if item["id"] not in covered and
            core["start"] <= item["locator"]["start"] < item["locator"]["end"] <= core["end"] and
            span(view["context_text"], locator(item["locator"]["start"] - view["context_start"],
                                              item["locator"]["end"] - view["context_start"])).strip()]


def verification_projection(response):
    return {key: response[key] for key in ("binding", "revision", "decision", "reasons", "evidence_handles")}


def generation_projection(request, response):
    return {**{key: response[key] for key in ("relevance", "coverage", "issue")},
            "candidate_count": len(response["candidates"]), "max_candidates": request["max_candidates"],
            "core_handles": uncovered_handles(request["view"], ())}


def candidate_manifest(request, response):
    view = request["view"]
    digest = sha(encode(view))
    return [candidate_receipt(revision_id(candidate, view["observation_id"], digest),
                              candidate["evidence_handles"]) for candidate in response["candidates"]]


def candidate_receipt(revision, handles):
    return sha(encode([revision, handles]))


def conflict_binding(execution_id, sequence, scope, purpose, units_sha256):
    return identity("conflict-authorization", [
        execution_id, sequence, COMPARE, VERSION, scope, CONFLICT_CRITERIA, purpose, units_sha256,
    ], normalize=False)


def bind_conflict(request, execution_id, sequence, purpose):
    return {**request, "execution_id": execution_id, "sequence": sequence, "purpose": purpose,
            "criteria": CONFLICT_CRITERIA, "binding": conflict_binding(
                execution_id, sequence, request["scope"], purpose, sha(encode(request["units"])))}


def conflict_projection(request, response):
    flags = [{"unit_ids": flag["unit_ids"],
              "affected_conditions_sha256": sorted(sha(nfc(text).encode()) for text in flag["affected_conditions"]),
              "rationale_sha256": sha(flag["rationale"].encode())} for flag in response["flags"]]
    return {"compared_unit_ids": [unit["unit_id"] for unit in request["units"]],
            "binding": response["binding"], "coverage": response["coverage"], "flags": flags}


def conflict_signature(flag):
    return frozenset(flag["unit_ids"]), tuple(flag["affected_conditions_sha256"])


def permits_candidate_text(candidate, text):
    """Conservative literal-copy guard for fields intended to contain paraphrases."""
    def normalized(value):
        return " ".join(re.findall(r"\w+", nfc(value).casefold()))

    source = normalized(text)
    padded_source = " " + source + " "
    fields = [candidate["text"], *(qualifier["text"] for qualifier in candidate["qualifiers"])]
    if isinstance(candidate["uncertainty"], str):
        fields.append(candidate["uncertainty"])
    literal = nfc(text).strip()
    for field in [candidate["language"], *fields, " ".join(fields)]:
        # A complete short source can still be reproduced. For sub-word and
        # short common tokens require a whole-field match, not a substring.
        value = nfc(field).strip()
        if literal and (literal == value or
                        (len(literal.split()) > 1 or len(literal) >= 12) and
                        re.search(r"(?<!\w)" + re.escape(literal) + r"(?!\w)", value)):
            return False
        fragment = normalized(field)
        if len(source) >= 24 and source in fragment:
            return False
        words = fragment.split()
        if any(" " + " ".join(words[index:index + 12]) + " " in padded_source
               for index in range(len(words) - 11)):
            return False
    return True


def validate_candidate(candidate, handles, kinds, max_spans):
    validate_type(candidate, "candidate")
    require(candidate["kind"] in kinds and 0 < len(candidate["evidence_handles"]) <= max_spans
            and set(candidate["evidence_handles"]) <= set(handles), "E_HANDLE")
    require(candidate["text"].strip() and all(q["text"].strip() for q in candidate["qualifiers"]),
            "E_CANDIDATE")


def validate_view(view):
    ids = set()
    if "core" in view:
        core = view["core"]
        require(view["context_start"] <= core["start"] < core["end"] <=
                view["context_start"] + len(view["context_text"]), "E_LOCATOR")
    for handle in view["handles"]:
        require(handle["id"] not in ids, "E_HANDLE")
        ids.add(handle["id"])
        location = handle["locator"]
        require(view["context_start"] <= location["start"] < location["end"] <=
                view["context_start"] + len(view["context_text"]), "E_LOCATOR")
        require(handle["id"] == evidence_id(view["observation_id"], location), "E_HANDLE")
    return ids


def validate_operation_input(request, limits):
    operation = request.get("operation") if isinstance(request, dict) else None
    require(operation in OPERATIONS, "E_OPERATION")
    validate(request, "extraction-operations", operation + "-input")
    entries = request["units"] if operation == COMPARE else [request]
    views = [entry["view"] for entry in entries]
    require(sum(len(view["context_text"].encode("utf-8")) for view in views)
            <= limits["evidence_view_bytes"], "E_VIEW_LIMIT")
    require(len({entry["unit_id"] for entry in entries}) == len(entries) if operation == COMPARE
            else True, "E_CONFLICT")
    for entry in entries:
        handles = validate_view(entry["view"])
        if "candidate" in entry:
            validate_candidate(entry["candidate"], handles, KINDS, limits["spans_per_unit"])
    if operation == VERIFY:
        view = request["view"]
        view_digest = sha(encode(view))
        require(request["revision"] == revision_id(request["candidate"], view["observation_id"],
                                                   view_digest), "E_REVISION")
        require(request["binding"] == verification_binding(request["execution_id"], request["sequence"],
                request["scope"], request["revision"], view_digest, request["criteria"]), "E_VERDICT")
        if request["criteria"] == EXCLUSION:
            require("core" in view and "covered_handles" in view and "coverage_units" in view,
                    "E_COVERAGE")
            handles = {handle["id"] for handle in view["handles"]}
            require(any(view["core"]["start"] <= h["locator"]["start"] < h["locator"]["end"] <=
                        view["core"]["end"] for h in view["handles"]), "E_COVERAGE")
            for candidate in view["coverage_units"]:
                validate_candidate(candidate, handles, KINDS, limits["spans_per_unit"])
            require(view["covered_handles"] == sorted({handle for candidate in view["coverage_units"]
                    for handle in candidate["evidence_handles"]}), "E_COVERAGE")
            require(request["candidate"] == exclusion_candidate(view), "E_COVERAGE")
        else:
            require(not ({"covered_handles", "coverage_units"} & view.keys()), "E_COVERAGE")
    else:
        require(all(not ({"covered_handles", "coverage_units"} & view.keys()) for view in views), "E_COVERAGE")
        if operation == COMPARE:
            require(request["binding"] == conflict_binding(request["execution_id"], request["sequence"],
                    request["scope"], request["purpose"], sha(encode(request["units"]))), "E_COMPARISON")


def validate_verdict(verdict, revision, handles, binding, *, projected=False):
    validate_type(verdict, "verdictProjection" if projected else "verdict")
    references = set(verdict["evidence_handles"])
    require(verdict["binding"] == binding and verdict["revision"] == revision
            and references <= set(handles), "E_VERDICT")
    if verdict["decision"] == "supported":
        require(verdict["reasons"] == ["faithful"] and references == set(handles), "E_VERDICT")
    else:
        require("faithful" not in verdict["reasons"], "E_VERDICT")
    require(projected or verdict["justification"].strip(), "E_VERDICT")


def validate_operation_output(request, response):
    operation = request["operation"]
    validate(response, "extraction-operations", operation + "-output")
    if operation == EXTRACT:
        candidates = response["candidates"]
        require((response["issue"] is None) == (response["coverage"] == "assessed"), "E_DISPOSITION")
        require(response["issue"] != "policy-unresolved" or not candidates, "E_DISPOSITION")
        require(len(candidates) <= request["max_candidates"], "E_CANDIDATE_LIMIT")
        require(not candidates or response["relevance"] == "relevant", "E_DISPOSITION")
        require(response["coverage"] != "unassessed" or not candidates, "E_DISPOSITION")
        require(response["relevance"] != "uncertain" or response["coverage"] != "assessed", "E_DISPOSITION")
        require(response["relevance"] != "relevant" or candidates or response["coverage"] != "assessed",
                "E_DISPOSITION")
        for candidate in candidates:
            validate_candidate(candidate, {h["id"] for h in request["view"]["handles"]},
                               request["allowed_kinds"], request["max_spans"])
    elif operation == VERIFY:
        validate_verdict(response, request["revision"], request["candidate"]["evidence_handles"], request["binding"])
    else:
        require(response["binding"] == request["binding"], "E_COMPARISON")
        members = {unit["unit_id"] for unit in request["units"]}
        seen = set()
        for flag in response["flags"]:
            pair = frozenset(flag["unit_ids"])
            require(pair <= members and pair not in seen and flag["rationale"].strip()
                    and all(condition.strip() for condition in flag["affected_conditions"])
                    and len({nfc(condition) for condition in flag["affected_conditions"]})
                    == len(flag["affected_conditions"]), "E_CONFLICT")
            seen.add(pair)

def validate_native_trace(trace):
    validate_type(trace, "nativeTrace")
    require(timestamp(trace["started_at"]) <= timestamp(trace["completed_at"]), "E_NATIVE_TRACE")
