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


def validate_candidate(candidate, handles, kinds, max_spans):
    validate_type(candidate, "candidate")
    require(candidate["kind"] in kinds and 0 < len(candidate["evidence_handles"]) <= max_spans
            and set(candidate["evidence_handles"]) <= set(handles), "E_HANDLE")
    require(candidate["text"].strip() and all(q["text"].strip() for q in candidate["qualifiers"]),
            "E_CANDIDATE")


def validate_view(view):
    ids = set()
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
        require(request["revision"] == revision_id(request["candidate"], view["observation_id"],
                                                   sha(encode(view))), "E_REVISION")


def validate_verdict(verdict, revision, handles):
    validate_type(verdict, "verdict")
    references = set(verdict["evidence_handles"])
    require(verdict["revision"] == revision and references <= set(handles), "E_VERDICT")
    if verdict["decision"] == "supported":
        require(verdict["reasons"] == ["faithful"] and references == set(handles), "E_VERDICT")
    else:
        require("faithful" not in verdict["reasons"], "E_VERDICT")
    require(verdict["justification"].strip(), "E_VERDICT")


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
        validate_verdict(response, request["revision"], request["candidate"]["evidence_handles"])
    else:
        members = {unit["unit_id"] for unit in request["units"]}
        seen = set()
        for flag in response["flags"]:
            pair = frozenset(flag["unit_ids"])
            require(pair <= members and pair not in seen and flag["rationale"].strip()
                    and all(condition.strip() for condition in flag["affected_conditions"]), "E_CONFLICT")
            seen.add(pair)

def validate_native_trace(trace):
    validate_type(trace, "nativeTrace")
    require(timestamp(trace["started_at"]) <= timestamp(trace["completed_at"]), "E_NATIVE_TRACE")
