"""Deterministic producer for discover-sources v0.2.0."""

from copy import deepcopy
from datetime import datetime, timezone
from uuid import uuid4

from .validation import (
    ContractViolation,
    artifact_path,
    effective_preferences,
    source_id,
    timestamp,
    validate_assignment,
    validate_catalog,
)

PUBLICATION_IDENTITY = {
    "agent_id": "A01",
    "skill_name": "discover-sources",
    "skill_version": "0.2.0",
}
EVIDENCE_FIELDS = {"sources", "coverage_gaps", "limitations", "attempts", "attempt_observability"}
ACCESS_ISSUES = {"blocked", "unavailable", "sign-in-required", "paywalled"}


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds").replace("+00:00", "Z")


def begin(assignment):
    validate_assignment(assignment)
    return {
        "assignment": deepcopy(assignment),
        "execution_id": str(uuid4()),
        "started_at": utc_now(),
    }


def build_catalog(run, evidence):
    if not isinstance(run, dict) or set(run) != {"assignment", "execution_id", "started_at"}:
        raise ContractViolation("Use the original begin output as the run context")
    assignment = run["assignment"]
    validate_assignment(assignment)
    if not isinstance(evidence, dict) or set(evidence) != EVIDENCE_FIELDS:
        raise ContractViolation("Evidence must contain exactly: " + ", ".join(sorted(EVIDENCE_FIELDS)))
    evidence = deepcopy(evidence)
    if not isinstance(evidence["sources"], list):
        raise ContractViolation("Evidence sources must be an array", path=["sources"])
    for index, source in enumerate(evidence["sources"]):
        if not isinstance(source, dict) or not isinstance(source.get("verified_url"), str):
            raise ContractViolation("Supply the observed identity URL", path=["sources", index, "verified_url"])
        if source.keys() & {"source_id", "validation_status"}:
            raise ContractViolation("Omit generated source_id and validation_status", path=["sources", index])
        try:
            source["source_id"] = source_id(source["verified_url"])
        except ContractViolation as error:
            raise ContractViolation(error.message, path=["sources", index, "verified_url"]) from error
        source["validation_status"] = "pending_technical_validation"

    catalog = {
        **deepcopy(run),
        **evidence,
        "schema_version": "1.1.0",
        "assignment_id": assignment["assignment_id"],
        "effective_preferences": effective_preferences(assignment),
        **PUBLICATION_IDENTITY,
        "completed_at": utc_now(),
        "artifact_path": artifact_path(assignment["assignment_id"], run["execution_id"]),
    }
    validate_for_publication(catalog, assignment)
    return catalog


def validate_for_publication(catalog, original_assignment):
    validate_assignment(original_assignment)
    validate_catalog(catalog, original_assignment)
    for field, expected in PUBLICATION_IDENTITY.items():
        if catalog[field] != expected:
            raise ContractViolation(f"Publication requires {field} to be {expected}", path=[field])
    if catalog["attempt_observability"] != "complete":
        if not catalog["limitations"]:
            raise ContractViolation("Explain incomplete attempt observability", path=["limitations"])
        return

    retrievals = {}
    for attempt in catalog["attempts"]:
        if attempt["operation"] == "retrieve" and "source_id" in attempt:
            retrievals.setdefault(attempt["source_id"], []).append(attempt)

    for index, source in enumerate(catalog["sources"]):
        attempts = retrievals.get(source["source_id"], [])
        successes = {
            timestamp(a["completed_at"]) for a in attempts if a["outcome"] == "succeeded"
        }
        if successes:
            if source["access_status"] != "accessible":
                raise ContractViolation(
                    "Successful retrieval requires accessible status", path=["sources", index, "access_status"],
                )
            if timestamp(source["retrieved_at"]) not in successes:
                raise ContractViolation(
                    "Match retrieved_at to a successful retrieval completion", path=["sources", index, "retrieved_at"],
                )
            continue

        conclusive = {}
        for attempt in attempts:
            issue = attempt.get("issue_code")
            if issue in ACCESS_ISSUES:
                instant = timestamp(attempt["completed_at"])
                conclusive.setdefault(instant, set()).add(issue)
        latest = conclusive[max(conclusive)] if conclusive else set()
        expected = next(iter(latest)) if len(latest) == 1 else "unverified"
        if source["access_status"] != expected:
            raise ContractViolation(
                f"Recorded retrievals require access_status {expected!r}",
                path=["sources", index, "access_status"],
            )
