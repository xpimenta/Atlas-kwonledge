"""Offline validation for the Atlas Knowledge research contracts."""

from copy import deepcopy
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry, Resource

ASSIGNMENT_SCHEMA = "research-assignment-1.1.0.schema.json"
CATALOG_SCHEMAS = {
    "1.0.0": "source-catalog-1.0.0-read-profile.schema.json",
    "1.1.0": "source-catalog-1.1.0.schema.json",
}
SCHEMAS = {}
for name in (ASSIGNMENT_SCHEMA, *CATALOG_SCHEMAS.values()):
    path = Path(__file__).with_name(name)
    schema = json.loads(path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    SCHEMAS[name] = schema

REGISTRY = Registry().with_resources(
    (schema["$id"], Resource.from_contents(schema)) for schema in SCHEMAS.values()
)
DEFAULTS = {
    "source_policy": "official-first",
    "languages": [],
    "source_types": [],
    "research_constraints": [],
}
FORMAT_CHECKER = Draft202012Validator.FORMAT_CHECKER
if not {"date", "date-time", "uri", "uuid"} <= FORMAT_CHECKER.checkers.keys():
    raise RuntimeError("Install the contract validation dependencies with the format extra")


def _validate(document, schema_name):
    Draft202012Validator(
        SCHEMAS[schema_name], registry=REGISTRY, format_checker=FORMAT_CHECKER
    ).validate(document)


def validate_assignment(assignment):
    _validate(assignment, ASSIGNMENT_SCHEMA)


def normalize_url(url):
    """Normalize a verified HTTP(S) identity URL without discarding resource selectors."""
    if not FORMAT_CHECKER.conforms(url, "uri") or not url.isascii():
        raise ValidationError("Identity URL must be an ASCII URI")

    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as error:
        raise ValidationError("Invalid identity URL authority") from error

    if (
        parts.scheme not in ("http", "https")
        or parts.hostname is None
        or "@" in parts.netloc
        or parts.netloc.endswith(":")
        or port == 0
    ):
        raise ValidationError("Identity URL must be HTTP(S) with a host and no userinfo")

    host = parts.hostname.lower()
    if parts.netloc.startswith("["):
        if not re.fullmatch(r"\[[0-9A-Fa-f:.]+\](?::[0-9]+)?", parts.netloc):
            raise ValidationError("Invalid IPv6 identity host")
        host = f"[{host}]"
    elif not re.fullmatch(r"[a-z0-9.-]+", host):
        raise ValidationError("Identity host must use ASCII DNS or IP spelling")

    default_port = {"http": 80, "https": 443}[parts.scheme]
    authority = host if port in (None, default_port) else f"{host}:{port}"
    query = "?" + parts.query if "?" in url.split("#", 1)[0] else ""
    fragment = "#" + parts.fragment if "#" in url else ""
    return f"{parts.scheme}://{authority}{parts.path or '/'}{query}{fragment}"


def source_id(verified_url):
    normalized = normalize_url(verified_url).encode("ascii")
    return "sha256:" + hashlib.sha256(normalized).hexdigest()


def effective_preferences(assignment):
    return {key: deepcopy(assignment.get(key, default)) for key, default in DEFAULTS.items()}


def artifact_path(assignment_id, execution_id):
    schema = SCHEMAS[CATALOG_SCHEMAS["1.1.0"]]
    for field, value in (("assignment_id", assignment_id), ("execution_id", execution_id)):
        Draft202012Validator(schema["properties"][field], format_checker=FORMAT_CHECKER).validate(value)
    return f"artifacts/research/assignment-{assignment_id}/{execution_id}.json"


def timestamp(value):
    # Python 3.9 expects three or six fractional digits in fromisoformat.
    value = re.sub(r"\.(\d+)", lambda match: "." + match[1].ljust(6, "0"), value)
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def validate_catalog(catalog, original_assignment=None):
    """Dispatch by stored version, then check v1.1.0 cross-field invariants."""
    version = catalog.get("schema_version") if isinstance(catalog, dict) else None
    if not isinstance(version, str) or version not in CATALOG_SCHEMAS:
        raise ValidationError("Unsupported or missing source catalog schema_version")
    _validate(catalog, CATALOG_SCHEMAS[version])
    if version == "1.0.0":
        if original_assignment is not None:
            raise ValidationError("Legacy catalog cannot verify an assignment snapshot")
        return

    assignment = catalog["assignment"]
    assignment_id = catalog["assignment_id"]
    if assignment_id != assignment["assignment_id"]:
        raise ValidationError("Catalog and embedded assignment identifiers differ")
    if original_assignment is not None:
        validate_assignment(original_assignment)
        if assignment != original_assignment:
            raise ValidationError("Embedded assignment differs from the original assignment")

    effective = effective_preferences(assignment)
    if catalog["effective_preferences"] != effective:
        raise ValidationError("Effective preferences differ from supplied values and defaults")

    execution_id = catalog["execution_id"]
    expected_path = artifact_path(assignment_id, execution_id)
    if catalog["artifact_path"] != expected_path:
        raise ValidationError("Artifact path must match the assignment and execution identifiers")

    started = timestamp(catalog["started_at"])
    completed = timestamp(catalog["completed_at"])
    if completed < started:
        raise ValidationError("Execution completion precedes start")

    seen = set()
    for source in catalog["sources"]:
        normalize_url(source["url"])
        identifier = source["source_id"]
        if identifier != source_id(source["verified_url"]):
            raise ValidationError("Source identifier differs from the verified URL hash")
        if identifier in seen:
            raise ValidationError(f"Duplicate source identifier: {identifier}")
        seen.add(identifier)
        if source["retrieved_at"] is not None:
            retrieved = timestamp(source["retrieved_at"])
            if not started <= retrieved <= completed:
                raise ValidationError("Retrieval timestamp falls outside the execution interval")

    attempt_ids = set()
    for attempt in catalog["attempts"]:
        identifier = attempt["attempt_id"]
        if identifier in attempt_ids:
            raise ValidationError(f"Duplicate attempt identifier: {identifier}")
        attempt_ids.add(identifier)

        attempt_start = timestamp(attempt["started_at"])
        attempt_end = timestamp(attempt["completed_at"])
        if attempt_end < attempt_start:
            raise ValidationError(f"Attempt {identifier} completion precedes start")
        if not started <= attempt_start <= attempt_end <= completed:
            raise ValidationError(f"Attempt {identifier} falls outside the execution interval")
        if "source_id" in attempt and attempt["source_id"] not in seen:
            raise ValidationError(f"Attempt {identifier} references an unknown source")
