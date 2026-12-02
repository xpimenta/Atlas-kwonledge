"""Cross-artifact invariants for an immutable extraction result."""

from collections import defaultdict

from ..research.validation import timestamp
from .acquisition import authorized_capture, observation_view, validate_observation, version_disposition, windows
from .contract import (
    COMPARE, EXCLUSION, EXTRACT, FIDELITY, VERIFY, VERSION, artifact_path, bind_conflict, bind_verification,
    candidate_from, candidate_receipt, conflict_binding, conflict_signature, coverage_request, duplicate_preimage,
    encode, evidence_id, exclusion_candidate, permits_candidate_text,
    require, revision_id, scope_for, sha, span, uncovered_handles, unit_occurrence, validate, validate_assignment,
    validate_candidate, validate_native_trace, validate_type, validate_verdict, verification_binding,
    verification_request,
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
        "observed_bytes": sum(a["observed_bytes"] or 0 for a in attempts), "acquisition_attempts": acquire,
        "unmeasured_acquisitions": sum(a["operation"] == "acquire" and not a["observed_bytes_complete"]
                                       for a in attempts),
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
    observed = 0
    unknown = False
    for sequence, attempt in enumerate(batch["attempts"], 1):
        selection = attempt["selection"]
        operation = attempt["operation"]
        attempt_start = timestamp(attempt["started_at"])
        attempt_end = timestamp(attempt["completed_at"]) if attempt["completed_at"] else None
        require(attempt["sequence"] == sequence and
                (selection is None if operation == COMPARE else selection in range(count)),
                "E_ATTEMPT")
        require(attempt["status"] != "interrupted" or sequence == len(batch["attempts"]), "E_JOURNAL")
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
                (attempt["view_sha256"] is not None) == (operation in (EXTRACT, VERIFY, COMPARE)) and
                ("candidate_manifest" in attempt) == (operation == EXTRACT and attempt["status"] == "succeeded"),
                "E_ATTEMPT")
        measured = attempt["observed_bytes"]
        measurement_complete = attempt["observed_bytes_complete"]
        if operation == "acquire":
            require(not unknown and observed < limits["observed_bytes"] and
                    (not measurement_complete or measured is not None)
                    and (attempt["status"] != "succeeded" or measurement_complete and measured > 0)
                    and attempt["projection_sha256"] is None and
                    (attempt["response_sha256"] is not None) == (attempt["status"] == "succeeded"),
                    "E_ATTEMPT")
            observed += measured or 0
            unknown = not measurement_complete
            require(observed <= limits["observed_bytes"] or attempt["issue"] in {"observed-byte-limit", "interrupted"},
                    "E_LIMITS")
        else:
            require(measured is None and not measurement_complete, "E_ATTEMPT")
        expected_binding = None
        if operation == VERIFY:
            revision = attempt["subject_revision"]
            exclusion = attempt["logical_id"].startswith("exclusion-")
            require(exclusion or attempt["logical_id"] == revision, "E_VERDICT")
            expected_binding = verification_binding(context["execution_id"], sequence, scope_for(batch["assignment"]),
                                                    revision, attempt["view_sha256"],
                                                    EXCLUSION if exclusion else FIDELITY)
        elif operation == COMPARE:
            require(attempt["logical_id"] in {"conflict-scan", "conflict-review"}, "E_COMPARISON")
            purpose = "scan" if attempt["logical_id"] == "conflict-scan" else "corroboration"
            expected_binding = conflict_binding(context["execution_id"], sequence, scope_for(batch["assignment"]),
                                                purpose, attempt["view_sha256"])
        require(attempt["verification_binding"] == expected_binding, "E_VERDICT")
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
            require((attempt["response_sha256"] is not None) == (attempt["status"] == "succeeded") and
                    (attempt["projection_sha256"] is not None) == (attempt["status"] == "succeeded"),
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
    interrupted = (None, "interrupted") in gaps
    require(not interrupted or not any(batch[key] for key in
            ("observations", "evidence", "units", "candidate_revisions", "traversal")), "E_JOURNAL")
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
    for observation_key, observation in observations.items():
        if observation["evidence_ref"] and root is not None:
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
        if observation_key in durable:
            literal = span(durable[observation_key], location)
            require(sha(literal.encode("utf-8")) == record["excerpt_sha256"] and
                    len(literal.encode("utf-8")) == record["excerpt_bytes"] and
                    record["excerpt"] in (None, literal), "E_EXCERPT")

    views, coverage_checks = validate_traversal(batch, attempts, observations, durable, gaps, limits, rows)
    window_attempts = {window["attempt"]: window for plan in batch["traversal"] for window in plan["windows"]
                       if window["attempt"] is not None}
    generated = {seq: a["candidate_manifest"] for seq, a in attempts.items() if "candidate_manifest" in a}
    require(interrupted or window_attempts.keys() == generated.keys(), "E_CANDIDATE_ACCOUNTING")
    receipts = defaultdict(list)
    revisions, references, verified_attempts = {}, set(), set(coverage_checks)
    for record in batch["candidate_revisions"]:
        revision, observation_key = record["revision"], record["observation_id"]
        generator = attempts.get(record["generator_attempt"])
        handles = set(record["evidence_handles"])
        require(observation_key in observations and
                generator and generator["sequence"] in window_attempts and generator["operation"] == EXTRACT
                and generator["status"] == "succeeded"
                and generator["selection"] == observations[observation_key]["selection"] and
                record["context_sha256"] == generator["view_sha256"] and
                handles <= evidence.keys() and all(evidence[h]["observation_id"] == observation_key
                                                   for h in handles), "E_REVISION")
        receipts[generator["sequence"]].append(candidate_receipt(revision, record["evidence_handles"]))
        if revision in revisions:
            require(record["disposition"] == "duplicate" and record["issue"] is None and
                    record["verification"] is None, "E_CANDIDATE_ACCOUNTING")
            continue
        references.update(handles)
        verification = record["verification"]
        if verification:
            attempt = attempts.get(verification["attempt"])
            verdict = verification["verdict"]
            require(attempt and attempt["operation"] == VERIFY and attempt["status"] == "succeeded"
                    and attempt["selection"] == generator["selection"] and
                    attempt["sequence"] > generator["sequence"] and attempt["sequence"] not in verified_attempts
                    and attempt["subject_revision"] == revision and attempt["view_sha256"] == record["context_sha256"]
                    and attempt["logical_id"] == revision
                    and attempt["projection_sha256"] == sha(encode(verdict)), "E_VERDICT")
            validate_verdict(verdict, revision, handles, attempt["verification_binding"], projected=True)
            verified_attempts.add(attempt["sequence"])
        state = record["disposition"]
        if state == "accepted":
            require(verification and verification["verdict"]["decision"] == "supported"
                    and record["issue"] is None, "E_VERDICT")
        elif state == "withheld":
            require((generator["selection"], record["issue"]) in gaps, "E_COVERAGE")
            if verification:
                decision = verification["verdict"]["decision"]
                require(record["issue"] == ("artifact-limit" if decision == "supported" else decision),
                        "E_VERDICT")
            else:
                require(record["issue"] != "artifact-limit", "E_VERDICT")
        else:
            require(verification is None and record["issue"] is None, "E_REVISION")
        revisions[revision] = record
    require(references == evidence.keys(), "E_EVIDENCE")
    require(interrupted or all(receipts[seq] == manifest for seq, manifest in generated.items()),
            "E_CANDIDATE_ACCOUNTING")
    require(interrupted or verified_attempts == {seq for seq, a in attempts.items()
            if a["operation"] == VERIFY and a["status"] == "succeeded"}, "E_VERDICT")

    keys, unit_ids, used, comparison_entries = {}, set(), set(), {}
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
        if observation["id"] in durable:
            require(permits_candidate_text(candidate, durable[observation["id"]]), "E_RETENTION")
        require(handles == record["evidence_handles"] and not pinned[index][1] and
                revision == revision_id(candidate, observation["id"], record["context_sha256"])
                and unit["unit_id"] == unit_occurrence(context["execution_id"], revision), "E_REVISION")
        verifier = attempts[record["verification"]["attempt"]]
        view = views.get(record["generator_attempt"])
        if view is not None:
            check_verification_request(batch, verification_request(scope_for(assignment), candidate, view, FIDELITY),
                                       verifier)
            comparison_entries[unit["unit_id"]] = {"unit_id": unit["unit_id"], "candidate": candidate, "view": view}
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

    omitted = {revision for revision, record in revisions.items() if record["issue"] == "artifact-limit"}
    by_revision = {unit["revision"]: unit for unit in batch["units"]}
    for sequence, window in window_attempts.items():
        eligible = {revision: record["evidence_handles"] for revision, record in revisions.items()
                    if revision in by_revision.keys() | omitted and record["generator_attempt"] <= sequence}
        view = views.get(sequence)
        if view is None:
            require(set(window["covered_handles"]) <= {h for handles in eligible.values() for h in handles},
                    "E_COVERAGE")
            continue  # Excerpt-only inputs rely on the journaled view and verdict binding.
        handles = {handle["id"] for handle in view["handles"]}
        proposals = [revision for revision, cited in eligible.items() if set(cited) <= handles]
        require(window["covered_handles"] == sorted({handle for revision in proposals
                for handle in eligible[revision]}), "E_COVERAGE")
        review = window["review"]
        if review is None:
            continue
        verifier = attempts[review["attempt"]]
        candidate = exclusion_candidate(view)
        require(verifier["subject_revision"] == revision_id(candidate, view["observation_id"],
                                                            verifier["view_sha256"])
                and set(review["verdict"]["evidence_handles"]) <= set(candidate["evidence_handles"])
                and all(revisions[r]["verification"]["attempt"] < review["attempt"] for r in proposals),
                "E_COVERAGE")
        if not omitted.intersection(proposals):
            request = coverage_request(scope_for(assignment), view, [candidate_from(by_revision[r]) for r in proposals])
            check_verification_request(batch, request, verifier)
    compared_ids = unit_ids | {unit_occurrence(context["execution_id"], revision) for revision in omitted}
    validate_comparison(batch["comparison"], attempts, compared_ids, gaps, comparison_entries,
                        scope_for(assignment), context["execution_id"], interrupted)
    calculated = accounting(batch["attempts"], batch["evidence"])
    for key, value in calculated.items():
        if key in {"observed_bytes", "unmeasured_acquisitions"}:
            continue
        limit = limits["total_calls" if key == "semantic_calls" else key]
        require(value <= limit, "E_LIMITS")
    successful = [a for a in attempts.values() if a["operation"] == "acquire" and a["status"] == "succeeded"]
    require(len(successful) == len(observations) or
            interrupted,
            "E_LIMITS")
    require(batch["accounting"] == calculated and batch["outcome"] == outcome(batch["units"], gaps), "E_OUTCOME")
    require(len(encode(batch)) <= limits["artifact_bytes"], "E_ARTIFACT_LIMIT")


def check_verification_request(batch, base, verifier):
    bound = bind_verification(base, batch["context"]["execution_id"], verifier["sequence"])
    require(verifier["input_sha256"] == sha(encode(bound)) and verifier["subject_revision"] == bound["revision"],
            "E_VERDICT")


def validate_traversal(batch, attempts, observations, durable, gaps, limits, rows):
    plans = set()
    views = {}
    coverage_checks = set()
    for plan in batch["traversal"]:
        observation_id = plan["observation_id"]
        require(observation_id in observations and observation_id not in plans, "E_COVERAGE")
        plans.add(observation_id)
        observation = observations[observation_id]
        index = observation["selection"]
        incomplete = any(selection == index for selection, _ in gaps)
        records = plan["windows"]
        require(len(records) <= plan["planned_count"] and
                (len(records) == plan["planned_count"] or incomplete), "E_COVERAGE")
        planned = None
        if observation_id in durable:
            planned = list(windows(durable[observation_id], limits["excerpt_bytes"], limits["evidence_view_bytes"]))
            require(len(planned) == plan["planned_count"] and
                    sha(encode([entry[2] for entry in planned])) == plan["plan_sha256"], "E_COVERAGE")
        end = 0
        for offset, window in enumerate(records):
            core, status = window["core"], window["status"]
            require(core["start"] == end < core["end"] <= observation["code_points"], "E_COVERAGE")
            end = core["end"]
            require(planned is None or core == planned[offset][2], "E_COVERAGE")
            generation = window["generation"]
            attempt = attempts.get(window["attempt"])
            review = window["review"]
            covered = window["covered_handles"]
            require(covered == sorted(covered), "E_COVERAGE")
            view = None
            if generation is not None:
                require(attempt and attempt["operation"] == EXTRACT and attempt["selection"] == index and
                        attempt["status"] == "succeeded" and attempt["logical_id"] == f"chunk-{offset}" and
                        generation["candidate_count"] == len(attempt["candidate_manifest"]) and
                        generation["candidate_count"] <= generation["max_candidates"] and
                        attempt["projection_sha256"] == sha(encode({**generation, "core": core,
                            "candidate_manifest": attempt["candidate_manifest"]})), "E_COVERAGE")
                if planned is not None:
                    view = observation_view(observation, rows[index]["source_id"], durable[observation_id],
                                            planned[offset])
                    views[attempt["sequence"]] = view
                    request = {"operation": EXTRACT, "version": VERSION,
                               "scope": scope_for(batch["assignment"]), "view": view,
                               "allowed_kinds": batch["assignment"]["policy"]["allowed_unit_kinds"],
                               "max_candidates": generation["max_candidates"], "max_spans": limits["spans_per_unit"]}
                    require(attempt["view_sha256"] == sha(encode(view)) and
                            attempt["input_sha256"] == sha(encode(request)), "E_COVERAGE")
                    require(set(covered) <= {item["id"] for item in view["handles"]}, "E_COVERAGE")
                    require(generation["core_handles"] == uncovered_handles(view, ()), "E_COVERAGE")
            else:
                require(window["attempt"] is None and not covered, "E_COVERAGE")
            if review is not None:
                verifier = attempts.get(review["attempt"])
                verdict = review["verdict"]
                require(attempt and generation["coverage"] == "assessed" and verifier and
                        verifier["operation"] == VERIFY and verifier["logical_id"] == f"exclusion-{offset}" and
                        verifier["selection"] == index and
                        verifier["sequence"] > attempt["sequence"] and verifier["status"] == "succeeded" and
                        verifier["sequence"] not in coverage_checks and
                        verifier["projection_sha256"] == sha(encode(verdict)), "E_COVERAGE")
                validate_verdict(verdict, verifier["subject_revision"], verdict["evidence_handles"],
                                 verifier["verification_binding"], projected=True)
                coverage_checks.add(verifier["sequence"])
            if status == "gap":
                require(incomplete, "E_COVERAGE")
            else:
                require(generation and generation["coverage"] == "assessed" and
                        generation["candidate_count"] < generation["max_candidates"] and
                        (planned is None or planned[offset][4]), "E_COVERAGE")
                require(review and review["verdict"]["decision"] == "supported" and
                        (status == "assessed") == bool(covered), "E_COVERAGE")
        if len(records) == plan["planned_count"]:
            require(end == observation["code_points"] and
                    sha(encode([record["core"] for record in records])) == plan["plan_sha256"], "E_COVERAGE")
    require(all(observation_id in plans or any(owner == obs["selection"] for owner, _ in gaps)
                for observation_id, obs in observations.items()), "E_COVERAGE")
    return views, coverage_checks


def validate_comparison(comparison, attempts, unit_ids, gaps, entries, scope, execution_id, interrupted):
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
    scan, review = comparison["scan_coverage"], comparison["review_projection"]
    scan_attempt, review_attempt = attempts.get(comparison["attempt"]), attempts.get(comparison["review_attempt"])
    require(bool(scan) == bool(scan_attempt) and bool(review) == bool(review_attempt), "E_COMPARISON")
    require(interrupted or {a["sequence"] for a in attempts.values()
            if a["operation"] == COMPARE and a["status"] == "succeeded"} ==
            {seq for seq in (comparison["attempt"], comparison["review_attempt"]) if seq}, "E_COMPARISON")
    if scan_attempt:
        group = {"compared_unit_ids": comparison["compared_unit_ids"]}
        flags = [{key: value for key, value in flag.items() if key != "review"} for flag in comparison["flags"]]
        require(scan_attempt["projection_sha256"] == sha(encode({**group, "coverage": scan, "flags": flags,
                "binding": scan_attempt["verification_binding"]}))
                and coverage == ("full" if scan == "full" and compared == unit_ids else "partial"),
                "E_COMPARISON")
        if compared <= entries.keys():
            request = {"operation": COMPARE, "version": VERSION, "scope": scope,
                       "units": [entries[unit_id] for unit_id in comparison["compared_unit_ids"]]}
            for attempt, purpose in ((scan_attempt, "scan"), (review_attempt, "corroboration")):
                if attempt:
                    bound = bind_conflict(request, execution_id, attempt["sequence"], purpose)
                    require(attempt["input_sha256"] == sha(encode(bound)) and
                            attempt["view_sha256"] == sha(encode(request["units"])), "E_COMPARISON")
        if review_attempt:
            require(review_attempt["view_sha256"] == scan_attempt["view_sha256"] and
                    review_attempt["projection_sha256"] == sha(encode({**group, **review,
                    "binding": review_attempt["verification_binding"]})), "E_COMPARISON")
            require(all(set(flag["unit_ids"]) <= compared for flag in review["flags"]), "E_COMPARISON")
    signatures = {conflict_signature(flag) for flag in review["flags"]} if review else set()
    pairs = set()
    for flag in comparison["flags"]:
        pair = frozenset(flag["unit_ids"])
        require(pair <= compared and pair not in pairs and comparison["attempt"] and
                (flag["review"] == "corroborated") == (conflict_signature(flag) in signatures), "E_COMPARISON")
        pairs.add(pair)
    require(coverage not in ("full", "partial") or comparison["attempt"], "E_COMPARISON")
    require(coverage not in ("partial", "unavailable") or
            (None, "conflict-coverage-incomplete") in gaps, "E_COMPARISON")
    require(all(flag["review"] != "pending" for flag in comparison["flags"]) or
            (None, "conflict-review-pending") in gaps, "E_COMPARISON")
