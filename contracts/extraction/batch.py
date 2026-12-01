"""Cross-artifact invariants for an immutable extraction result."""

from collections import Counter

from ..research.validation import timestamp
from .acquisition import authorized_capture, validate_observation, version_disposition
from .contract import (
    COMPARE, EXTRACT, VERIFY, artifact_path, candidate_from, duplicate_preimage, encode, evidence_id,
    require, revision_id, sha, span, unit_occurrence, validate, validate_assignment, validate_candidate,
    validate_native_trace, validate_type, validate_verdict,
)
from .storage import read_workspace
from .verification import independent


def outcome(units, gaps):
    if gaps:
        return "partial" if units else "failed"
    return "complete" if units else "no_units"


def observability(attempts):
    if not attempts:
        return "unavailable"
    return "complete" if all(item["native_trace"] for item in attempts) else "partial"


def charge(observation):
    original = observation["versions"]["original"]
    return observation["representation_bytes"] + (original["bytes"] if original else 0)


def accounting(attempts, evidence):
    acquire = sum(attempt["operation"] == "acquire" for attempt in attempts)
    retries = sum(attempt["operation"] != "acquire" and attempt["retry"] > 0 for attempt in attempts)
    semantic = len(attempts) - acquire
    return {
        "observed_bytes": sum(a["observed_bytes"] for a in attempts), "acquisition_attempts": acquire,
        "retained_bytes": sum(record["excerpt_bytes"] for record in evidence if record["excerpt"] is not None),
        "semantic_calls": semantic, "total_retries": retries, "initial_calls": semantic - retries,
    }


def validate_context(context, assignment, bindings):
    validate_type(context, "context")
    require(context["assignment_sha256"] == sha(encode(assignment))
            and context["original_assignments"] == bindings, "E_ASSIGNMENT_BINDING")
    expected = artifact_path(assignment["assignment_id"], context["execution_id"])
    require(context["artifact_path"] == expected, "E_PATH")
    generator, verifier = context["generator"], context["verifier"]
    require(generator is None or generator["level"] == "generator" and generator["model"] is not None,
            "E_ROUTE")
    require(verifier is None or verifier["level"] != "generator", "E_ROUTE")
    require(context["test_mode"] or all(not route["test_double"] for route in (generator, verifier) if route),
            "E_ROUTE")


def validate_attempts(batch, context, count, limits):
    attempts = {}
    logical = {}
    native = set()
    started = timestamp(context["started_at"])
    last = started
    completed = timestamp(batch["completed_at"])
    for sequence, attempt in enumerate(batch["attempts"], 1):
        selection = attempt["selection"]
        operation = attempt["operation"]
        attempt_start = timestamp(attempt["started_at"])
        attempt_end = timestamp(attempt["completed_at"]) if attempt["completed_at"] else None
        require(attempt["sequence"] == sequence and
                (selection is None if operation == COMPARE else selection in range(count)),
                "E_ATTEMPT")
        require(last <= attempt_start <= completed and
                (attempt_end is None and attempt["status"] == "interrupted" or
                 attempt_end is not None and attempt_start <= attempt_end <= completed
                 and attempt["status"] != "interrupted"), "E_CHRONOLOGY")
        last = attempt_end or attempt_start
        base = (operation, selection, attempt["logical_id"])
        retry = logical.get(base, 0)
        require(retry == attempt["retry"] and (operation == "acquire" or
                retry <= limits["retries_per_operation"]), "E_ATTEMPT")
        logical[base] = retry + 1
        require((attempt["status"] == "succeeded") == (attempt["issue"] is None), "E_ATTEMPT")
        require((attempt["subject_revision"] is not None) == (operation == VERIFY) and
                (attempt["view_sha256"] is not None) == (operation in (EXTRACT, VERIFY)), "E_ATTEMPT")
        require((attempt["observed_bytes"] > 0) == (operation == "acquire" and
                attempt["status"] == "succeeded"), "E_ATTEMPT")
        if attempt["native_trace"] is not None:
            require(attempt_end is not None, "E_NATIVE_TRACE")
            trace = attempt["native_trace"]
            validate_native_trace(trace)
            key = (trace["tool"], trace["call_id"])
            require(key not in native, "E_NATIVE_TRACE")
            native.add(key)
        if operation != "acquire":
            route = context["verifier"] if operation == VERIFY or attempt["logical_id"] == "conflict-review" else context["generator"]
            require(route and route["id"] == attempt["route"], "E_ROUTE")
            if operation == VERIFY or attempt["logical_id"] == "conflict-review":
                require(independent(context["generator"], route, context["test_mode"]), "E_ROUTE")
            require((attempt["response_sha256"] is not None) == (attempt["status"] == "succeeded"),
                    "E_ATTEMPT")
        attempts[sequence] = attempt
    return attempts


def validate_batch(batch, assignment, context, rows, bindings, *, root=None):
    """Check a batch against trusted context and independently validated catalogs.

    The caller authenticates the originating journal. Excerpt-only records depend on the
    journaled original span check, since the capture itself is deliberately not retained.
    """
    validate_assignment(assignment)
    validate_context(context, assignment, bindings)
    validate(batch, "extraction-batch")
    require(batch["assignment"] == assignment and batch["context"] == context, "E_CONTEXT")
    require(len(rows) == len(assignment["sources"]), "E_CATALOG_OCCURRENCE")
    completed = timestamp(batch["completed_at"])
    require(timestamp(context["started_at"]) <= completed, "E_CHRONOLOGY")
    limits = assignment["policy"]["limits"]
    attempts = validate_attempts(batch, context, len(rows), limits)
    gaps = {(gap["selection"], gap["code"]) for gap in batch["coverage_gaps"]}
    limitations = {(item["selection"], item["code"]) for item in batch["limitations"]}
    require(all(selection is None or selection in range(len(rows)) for selection, _ in gaps | limitations),
            "E_COVERAGE")
    mode = observability(attempts.values())
    require(batch["attempt_observability"] == mode and
            ((None, "native-telemetry-unavailable") in limitations) == (mode != "complete"), "E_ATTEMPT")

    observations, by_selection, pinned = {}, {}, {}
    for observation in batch["observations"]:
        key, index = observation["id"], observation["selection"]
        require(key not in observations and index not in by_selection and index < len(rows), "E_OBSERVATION")
        selection = assignment["sources"][index]
        validate_observation(observation, selection, rows[index], context["started_at"], batch["completed_at"])
        require(observation["method"] in assignment["policy"]["allowed_acquisition_methods"],
                "E_OBSERVATION")
        captured = timestamp(observation["recovered_at"] or observation["captured_at"])
        require(any(a["operation"] == "acquire" and a["selection"] == index and
                    a["status"] == "succeeded" and a["observed_bytes"] == charge(observation) and
                    a["response_sha256"] == observation["representation_sha256"] and
                    timestamp(a["started_at"]) <= captured <= timestamp(a["completed_at"])
                    for a in attempts.values()), "E_OBSERVATION")
        observations[key], by_selection[index] = observation, observation
        pinned[index] = version_disposition(observation, rows[index]["content_version"], selection.get("pin"))

    require(len(batch["source_dispositions"]) == len(rows), "E_DISPOSITIONS")
    for index, disposition in enumerate(batch["source_dispositions"]):
        expected = by_selection.get(index)
        require(disposition["selection"] == index and
                disposition["observation_id"] == (expected["id"] if expected else None), "E_DISPOSITIONS")
        comparison, issue = pinned.get(index, ("unknown", None))
        source_gaps = {code for owner, code in gaps if owner == index}
        source_limitations = {code for owner, code in limitations if owner == index}
        require(disposition["version_comparison"] == comparison and
                set(disposition["issues"]) == source_gaps | source_limitations, "E_DISPOSITIONS")
        require(not issue or issue in source_gaps, "E_VERSION")
        require(comparison != "changed" or "version-changed" in source_limitations, "E_VERSION")
        require(not expected or expected["coverage"] == "full" or
                "partial-representation" in source_gaps, "E_COVERAGE")
        expected_status = ("assessed" if not source_gaps else "incomplete") if expected else "unavailable"
        require(disposition["status"] == expected_status and (expected is not None or source_gaps),
                "E_DISPOSITIONS")

    evidence, durable = {}, {}
    for record in batch["evidence"]:
        key, observation_key, location = record["id"], record["observation_id"], record["locator"]
        require(key not in evidence and observation_key in observations, "E_EVIDENCE")
        observation = observations[observation_key]
        require(key == evidence_id(observation_key, location) and
                0 <= location["start"] < location["end"] <= observation["code_points"], "E_LOCATOR")
        require(record["excerpt_bytes"] <= limits["excerpt_bytes"] and
                location["end"] - location["start"] <= record["excerpt_bytes"] <=
                4 * (location["end"] - location["start"]), "E_EVIDENCE")
        if record["excerpt"] is not None:
            data = record["excerpt"].encode("utf-8")
            require(assignment["policy"]["evidence_retention"] == "minimal-permitted-excerpt" and
                    observation["retention_basis"] and
                    len(record["excerpt"]) == location["end"] - location["start"] and
                    len(data) == record["excerpt_bytes"] and sha(data) == record["excerpt_sha256"],
                    "E_EXCERPT")
        evidence[key] = record
        if observation["evidence_ref"] and root is not None:
            if observation_key not in durable:
                ref = observation["evidence_ref"]
                data = read_workspace(root, ref["path"], limits["observed_bytes"] * 6 + 16384)
                capture = authorized_capture(data, ref, rows[observation["selection"]]["source_id"],
                                             limits["observed_bytes"])
                text = capture["text"]
                require(sha(text.encode("utf-8")) == observation["representation_sha256"]
                        and len(text.encode("utf-8")) == observation["representation_bytes"]
                        and len(text) == observation["code_points"], "E_REPRESENTATION")
                for name in ("origin", "capture_tool", "captured_at", "coverage", "representation",
                             "transformation", "retention_basis"):
                    require(capture[name] == observation[name], "E_OBSERVATION")
                require(capture["publisher"] == observation["versions"]["publisher"], "E_VERSION")
                durable[observation_key] = text
            literal = span(durable[observation_key], location)
            require(sha(literal.encode("utf-8")) == record["excerpt_sha256"] and
                    len(literal.encode("utf-8")) == record["excerpt_bytes"] and
                    record["excerpt"] in (None, literal), "E_EXCERPT")

    revisions, references, verified_attempts = {}, set(), set()
    for record in batch["candidate_revisions"]:
        revision, observation_key = record["revision"], record["observation_id"]
        generator = attempts.get(record["generator_attempt"])
        handles = set(record["evidence_handles"])
        require(revision not in revisions and observation_key in observations and
                generator and generator["operation"] == EXTRACT and generator["status"] == "succeeded"
                and generator["selection"] == observations[observation_key]["selection"] and
                record["context_sha256"] == generator["view_sha256"] and
                handles <= evidence.keys() and all(evidence[h]["observation_id"] == observation_key
                                                   for h in handles), "E_REVISION")
        references.update(handles)
        verification = record["verification"]
        if verification:
            attempt = attempts.get(verification["attempt"])
            verdict = verification["verdict"]
            require(attempt and attempt["operation"] == VERIFY and attempt["status"] == "succeeded"
                    and attempt["selection"] == generator["selection"] and
                    attempt["sequence"] > generator["sequence"] and attempt["sequence"] not in verified_attempts
                    and attempt["subject_revision"] == revision and attempt["view_sha256"] == record["context_sha256"]
                    and attempt["response_sha256"] == sha(encode(verdict)), "E_VERDICT")
            validate_verdict(verdict, revision, handles)
            verified_attempts.add(attempt["sequence"])
        state = record["disposition"]
        if state == "accepted":
            require(verification and verification["verdict"]["decision"] == "supported"
                    and record["issue"] is None, "E_VERDICT")
        elif state == "withheld":
            require((generator["selection"], record["issue"]) in gaps, "E_COVERAGE")
        else:
            require(verification is None and record["issue"] is None, "E_REVISION")
        revisions[revision] = record
    require(references == evidence.keys(), "E_EVIDENCE")
    require(all(count <= 8 for count in Counter(r["generator_attempt"] for r in revisions.values()).values()),
            "E_CANDIDATE_LIMIT")

    keys, unit_ids, used = {}, set(), set()
    accepted = {revision for revision, record in revisions.items() if record["disposition"] == "accepted"}
    for unit in batch["units"]:
        candidate = candidate_from(unit)
        revision = unit["revision"]
        require(revision in accepted, "E_VERDICT")
        accepted.remove(revision)
        record = revisions[revision]
        observation = observations[record["observation_id"]]
        index = observation["selection"]
        handles = candidate["evidence_handles"]
        validate_candidate(candidate, record["evidence_handles"], assignment["policy"]["allowed_unit_kinds"],
                           limits["spans_per_unit"])
        require(handles == record["evidence_handles"] and not pinned[index][1] and
                revision == revision_id(candidate, observation["id"], record["context_sha256"])
                and unit["unit_id"] == unit_occurrence(context["execution_id"], revision), "E_REVISION")
        verifier = attempts[record["verification"]["attempt"]]
        captured = timestamp(observation["recovered_at"] or observation["captured_at"])
        generated = timestamp(attempts[record["generator_attempt"]]["started_at"])
        require(captured <= generated <= timestamp(verifier["completed_at"]) <=
                timestamp(unit["extracted_at"]) <= completed, "E_CHRONOLOGY")
        locations = []
        for handle in handles:
            item = evidence[handle]
            require(item["excerpt"] is not None or observation["evidence_ref"], "E_DURABILITY")
            used.add(handle)
            locations.append(item["locator"])
        preimage = duplicate_preimage(candidate, rows[index]["source_id"], observation, locations)
        key = sha(preimage)
        require(unit["unit_key"] == key and key not in keys, "E_UNIT_KEY")
        keys[key] = preimage
        unit_ids.add(unit["unit_id"])
    require(not accepted and len(unit_ids) == len(batch["units"]) <= limits["accepted_units"]
            and all(record["excerpt"] is None or key in used for key, record in evidence.items()), "E_UNIT")

    validate_comparison(batch["comparison"], attempts, unit_ids, gaps)
    calculated = accounting(batch["attempts"], batch["evidence"])
    for key, value in calculated.items():
        limit = limits["total_calls" if key == "semantic_calls" else key]
        require(value <= limit, "E_LIMITS")
    require(calculated["observed_bytes"] == sum(map(charge, observations.values())) or
            (None, "interrupted") in gaps and not observations, "E_LIMITS")
    require(batch["accounting"] == calculated and batch["outcome"] == outcome(batch["units"], gaps), "E_OUTCOME")
    require(len(encode(batch)) <= limits["artifact_bytes"], "E_ARTIFACT_LIMIT")


def validate_comparison(comparison, attempts, unit_ids, gaps):
    count = len(unit_ids)
    coverage = comparison["coverage"]
    require((coverage == "not-applicable") == (count < 2), "E_COMPARISON")
    for field, logical in (("attempt", "conflict-scan"), ("review_attempt", "conflict-review")):
        if comparison[field] is not None:
            attempt = attempts.get(comparison[field])
            require(attempt and attempt["operation"] == COMPARE and attempt["logical_id"] == logical
                    and attempt["status"] == "succeeded", "E_COMPARISON")
    if comparison["review_attempt"]:
        require(comparison["attempt"] and comparison["review_attempt"] > comparison["attempt"],
                "E_COMPARISON")
    compared = set(comparison["compared_unit_ids"])
    require(compared <= unit_ids and (not compared if not comparison["attempt"] else len(compared) >= 2),
            "E_COMPARISON")
    require(coverage != "full" or compared == unit_ids, "E_COMPARISON")
    pairs = set()
    for flag in comparison["flags"]:
        pair = frozenset(flag["unit_ids"])
        require(pair <= compared and pair not in pairs and comparison["attempt"] and
                (flag["review"] == "pending" or comparison["review_attempt"]), "E_COMPARISON")
        pairs.add(pair)
    require(coverage not in ("full", "partial") or comparison["attempt"], "E_COMPARISON")
    require(coverage not in ("partial", "unavailable") or
            (None, "conflict-coverage-incomplete") in gaps, "E_COMPARISON")
    require(all(flag["review"] != "pending" for flag in comparison["flags"]) or
            (None, "conflict-review-pending") in gaps, "E_COMPARISON")
