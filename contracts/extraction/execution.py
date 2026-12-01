"""Bounded A01 extraction from independently bound inputs to a verified batch."""

from copy import deepcopy
from time import monotonic
from uuid import uuid4

from jsonschema import ValidationError

from ..research.execution import utc_now
from ..research.validation import normalize_url
from .acquisition import AcquisitionIssue, authorized_capture, bind_capture, version_disposition
from .batch import accounting, charge, observability, outcome, validate_batch, validate_context
from .contract import (
    COMPARE, EXTRACT, VERIFY, MAX_RESPONSE_BYTES, VERSION, Rejected, artifact_path, candidate_from,
    decode, duplicate_preimage, encode, evidence_id, locator, nfc, require, revision_id, scope_for, sha, span,
    unit_occurrence, validate_native_trace, validate_operation_input, validate_operation_output, validate_type,
)
from .storage import Journal, load_sources, read_workspace
from .verification import RouteUnavailable, SemanticResponse, independent


def empty_comparison(state="not-applicable"):
    return {"coverage": state, "attempt": None, "review_attempt": None, "compared_unit_ids": [], "flags": []}


def build_batch(assignment, context, elapsed_ms, attempts, observations, versions, evidence, units,
                revisions, comparison, gaps, limitations):
    dispositions = []
    by_selection = {observation["selection"]: observation["id"] for observation in observations}
    for index in range(len(assignment["sources"])):
        source_gaps = {code for owner, code in gaps if owner == index}
        issues = sorted(source_gaps | {code for owner, code in limitations if owner == index})
        dispositions.append({"selection": index, "observation_id": by_selection.get(index),
                             "status": ("incomplete" if source_gaps else "assessed")
                             if index in by_selection else "unavailable",
                             "version_comparison": versions.get(index, "unknown"), "issues": issues})

    def issues_from(items):
        return [{"selection": source, "code": code} for source, code in
                sorted(items, key=lambda pair: (-1 if pair[0] is None else pair[0], pair[1]))]

    mode = observability(attempts)
    limitations = limitations - {(None, "native-telemetry-unavailable")}
    if mode != "complete":
        limitations.add((None, "native-telemetry-unavailable"))
    return {
        "contract_version": VERSION, "agent_id": "A01", "skill_name": "extract-knowledge",
        "skill_version": VERSION, "extraction_profile_version": VERSION,
        "assignment": assignment, "context": context, "completed_at": utc_now(), "elapsed_ms": elapsed_ms,
        "outcome": outcome(units, gaps), "source_dispositions": dispositions, "observations": observations,
        "evidence": list(evidence.values()), "units": units, "candidate_revisions": list(revisions.values()),
        "comparison": comparison, "coverage_gaps": issues_from(gaps), "limitations": issues_from(limitations),
        "attempts": attempts, "attempt_observability": mode,
        "accounting": accounting(attempts, evidence.values()),
    }


def _windows(text, excerpt_bytes, view_bytes):
    """Yield unchanged code-point slices. Keep adjacent context on both sides when it fits."""
    widths = bytes(len(char.encode("utf-8")) for char in text)
    # At most one quarter of a view per excerpt, leaving room for surrounding context.
    maximum = min(excerpt_bytes, max(1, view_bytes // 4))
    if any(width > maximum for width in widths):
        raise Rejected("E_VIEW_LIMIT")
    group = []
    used = 0
    for start, end, size in _segments(text, widths, maximum):
        if group and (len(group) >= 12 or used + size > max(maximum, view_bytes // 2)):
            yield _surround(widths, group, used, view_bytes)
            group, used = [], 0
        group.append((start, end))
        used += size
    if group:
        yield _surround(widths, group, used, view_bytes)


def _segments(text, widths, maximum):
    start = size = 0
    for end, (char, width) in enumerate(zip(text, widths)):
        if size + width > maximum:
            yield start, end, size
            start, size = end, 0
        size += width
        boundary = char == "\n" or (char in ".!?" and end + 1 < len(text) and text[end + 1] in " \t")
        if boundary:
            yield start, end + 1, size
            start, size = end + 1, 0
    if size:
        yield start, len(text), size


def _surround(widths, group, used, limit):
    left, right = group[0][0], group[-1][1]
    pool = min((limit - used) // 2, 4000)
    remaining = pool
    while left > 0 and widths[left - 1] <= remaining:
        left -= 1
        remaining -= widths[left]
    remaining = pool
    while right < len(widths) and widths[right] <= remaining:
        remaining -= widths[right]
        right += 1
    return left, right, group


class Extraction:
    """Single execution. All callbacks are supplied by the trusted host."""

    def __init__(self, root, assignment, originals, *, prompts, generator=None, verifier=None,
                 public=None, test_mode=False, prior_originals=None):
        self.root = root
        self.assignment = deepcopy(assignment)
        self.rows, self.bindings = load_sources(root, self.assignment, originals)
        self.policy = self.assignment["policy"]
        self.limits = self.policy["limits"]
        self.scope = scope_for(self.assignment)
        if self.assignment.get("continuation"):
            previous = self.assignment["continuation"]
            prior = _recover(root, self.assignment["assignment_id"], previous["execution_id"],
                             originals=prior_originals or originals, original_assignment=None, allow_seal=False)
            require(sha(encode(prior)) == previous["batch_sha256"] and prior["outcome"] in ("partial", "failed"),
                    "E_CONTINUATION")
            require(scope_for(prior["assignment"]) == self.scope, "E_CONTINUATION")
            unresolved = {gap["selection"] for gap in prior["coverage_gaps"]}
            prior_sources = prior["assignment"]["sources"]
            eligible = prior_sources if None in unresolved else [prior_sources[i] for i in unresolved]
            require(all(any(_occurrence(s) == _occurrence(previous) for previous in eligible)
                        for s in self.assignment["sources"]), "E_CONTINUATION")
        self.prompts = dict(prompts)
        require(all(isinstance(self.prompts.get(op), str) and self.prompts[op].strip()
                    for op in (EXTRACT, VERIFY, COMPARE)), "E_PROMPTS")
        self.generator, self.verifier, self.public = generator, verifier, public
        if public is not None:
            require(public.verified_bounded_dispatch and public.zero_incremental_cost
                    and callable(public.fetch), "E_ACQUISITION_ROUTE")
            validate_type(public.tool, "token")
        execution_id = str(uuid4())
        self.context = {
            "assignment_sha256": sha(encode(self.assignment)), "execution_id": execution_id,
            "started_at": utc_now(), "artifact_path": artifact_path(self.assignment["assignment_id"], execution_id),
            "original_assignments": self.bindings, "generator": generator.describe() if generator else None,
            "verifier": verifier.describe() if verifier else None, "test_mode": test_mode,
        }
        validate_context(self.context, self.assignment, self.bindings)
        self.journal = Journal(root, self.assignment["assignment_id"], execution_id)
        self.attempts = []
        self.observations = []
        self.versions = {}
        self.evidence = {}
        self.units = []
        self.revisions = {}
        self.keys = {}
        self.views = {}
        self.gaps = set()
        self.limitations = set()
        self.comparison = empty_comparison()
        self.started_clock = monotonic()

    def start_attempt(self, operation, index, logical_id, retry, route, request):
        attempt = {
            "sequence": len(self.attempts) + 1, "selection": index, "operation": operation,
            "logical_id": logical_id, "retry": retry, "route": route, "input_sha256": sha(encode(request)),
            "subject_revision": request["revision"] if operation == VERIFY else None,
            "view_sha256": sha(encode(request["view"])) if operation in (EXTRACT, VERIFY) else None,
            "started_at": utc_now(), "completed_at": None, "status": "interrupted", "issue": "interrupted",
            "response_sha256": None, "observed_bytes": 0, "native_trace": None,
        }
        validate_type(attempt, "attempt")
        self.journal.write(f"dispatch-{attempt['sequence']:03}.json", encode(attempt))
        self.attempts.append(attempt)
        return attempt

    def finish_attempt(self, attempt, status, issue=None, digest=None, observed_bytes=0, native_trace=None):
        if native_trace is not None:
            try:
                validate_native_trace(native_trace)
                trace_identity = (native_trace["tool"], native_trace["call_id"])
                require(not any(item["native_trace"] is not None and
                                (item["native_trace"]["tool"], item["native_trace"]["call_id"]) == trace_identity
                                for item in self.attempts), "E_NATIVE_TRACE")
            except (ValidationError, ValueError, TypeError):
                native_trace = None
        completed = {**attempt, "status": status, "completed_at": utc_now(), "issue": issue,
                     "response_sha256": digest, "observed_bytes": observed_bytes, "native_trace": native_trace}
        validate_type(completed, "attempt")
        self.journal.write(f"result-{attempt['sequence']:03}.json", encode(completed))
        attempt.update(completed)

    def acquire(self, index, selection, row):
        method = "authorized-evidence" if "evidence_ref" in selection else "public-fetch"
        limits = self.limits
        remaining = limits["observed_bytes"] - sum(map(charge, self.observations))
        if remaining <= 0:
            return None, "observed-byte-limit"
        url = normalize_url(row["verified_url"])
        if method == "public-fetch":
            if self.public is None:
                return None, "unavailable"
            try:
                self.public.authorize(url)
            except AcquisitionIssue as error:
                return None, error.code
        for retry in range(2 if method == "public-fetch" else 1):
            if sum(a["operation"] == "acquire" for a in self.attempts) >= limits["acquisition_attempts"]:
                return None, "acquisition-limit"
            ref = selection.get("evidence_ref")
            request = {"method": method, "source_id": row["source_id"], "url": url,
                       "evidence_ref": ref, "remaining_observed_bytes": remaining}
            attempt = self.start_attempt("acquire", index, "source-capture", retry,
                                         "authorized-file" if ref else self.public.tool, request)
            try:
                if ref:
                    data = read_workspace(self.root, ref["path"], remaining * 6 + 16384)
                    result = authorized_capture(data, ref, row["source_id"], remaining)
                    recovered_at = utc_now()
                else:
                    result = self.public.fetch(url, remaining, self.public.authorize)
                    recovered_at = None
                captured = bind_capture(index, selection, row, method, result, remaining,
                                        self.context["started_at"], public=self.public, recovered_at=recovered_at)
            except AcquisitionIssue as error:
                issue = error.code
            except OSError:
                issue = "unavailable"
            except Rejected as error:
                issue = "observed-byte-limit" if error.code in {"E_OBSERVED_LIMIT", "E_FILE_SIZE"} else "invalid-capture"
            except (ValueError, ValidationError, TypeError, RecursionError):
                issue = "invalid-capture"
            else:
                self.finish_attempt(attempt, "succeeded", digest=captured[0]["representation_sha256"],
                                    observed_bytes=charge(captured[0]),
                                    native_trace=None if ref else result.native_trace)
                return captured, None
            self.finish_attempt(attempt, "unavailable" if issue == "unavailable" else "rejected", issue)
            if issue != "transient":
                return None, issue
        return None, issue

    def initial_remaining(self):
        counts = accounting(self.attempts, ())
        return min(self.limits["initial_calls"] - counts["initial_calls"],
                   self.limits["total_calls"] - counts["semantic_calls"])

    def semantic(self, route, index, logical_id, request, *, reserve=0):
        operation = request["operation"]
        try:
            validate_operation_input(request, self.limits)
            encoded = encode(request)
        except (ValueError, ValidationError):
            return None, None, "evidence-view-limit"
        if route is None:
            return None, None, "verifier-unavailable" if operation == VERIFY else "unavailable"

        issue = "semantic-limit"
        for retry in range(1 + self.limits["retries_per_operation"]):
            counts = accounting(self.attempts, ())
            if counts["semantic_calls"] + reserve >= self.limits["total_calls"]:
                break
            if (retry and counts["total_retries"] >= self.limits["total_retries"]
                    or not retry and self.initial_remaining() <= reserve):
                break
            attempt = self.start_attempt(operation, index, logical_id, retry, route.route_id, request)
            native_trace = None
            try:
                raw = route.invoke(self.prompts[operation], encoded, MAX_RESPONSE_BYTES)
                if isinstance(raw, SemanticResponse):
                    native_trace, raw = raw.native_trace, raw.payload
                response = decode(raw, MAX_RESPONSE_BYTES)
                validate_operation_output(request, response)
            except (RouteUnavailable, TimeoutError, ConnectionError):
                issue = "verifier-unavailable" if operation == VERIFY else "unavailable"
                self.finish_attempt(attempt, "unavailable", issue)
            except (ValueError, ValidationError, TypeError, RecursionError):
                issue = "invalid-response"
                self.finish_attempt(attempt, "rejected", issue, native_trace=native_trace)
            else:
                self.finish_attempt(attempt, "succeeded", digest=sha(encode(response)), native_trace=native_trace)
                return response, attempt["sequence"], None
        return None, None, issue

    def extract_source(self, index, text, observation):
        if not (observation["evidence_ref"] or
                observation["retention_basis"] and self.policy["evidence_retention"] == "minimal-permitted-excerpt"):
            self.gaps.add((index, "no-durable-evidence"))
            return
        if self.generator is None:
            self.gaps.add((index, "generator-unavailable"))
        if not independent(self.context["generator"], self.context["verifier"], self.context["test_mode"]):
            self.gaps.add((index, "verifier-unavailable"))
            return
        try:
            for chunk, (start, end, locations) in enumerate(
                    _windows(text, self.limits["excerpt_bytes"], self.limits["evidence_view_bytes"])):
                count = min(3, self.limits["accepted_units"] - len(self.units),
                            120 - len(self.revisions), self.initial_remaining() - 1)
                if count <= 0:
                    issue = "unit-limit" if len(self.units) >= self.limits["accepted_units"] else "semantic-limit"
                    self.gaps.add((index, issue))
                    return
                locators = [locator(left, right) for left, right in locations]
                handles = {evidence_id(observation["id"], loc): loc for loc in locators}
                view = {
                    "observation_id": observation["id"], "source_id": self.rows[index]["source_id"],
                    "origin_url": observation["origin"]["url"], "versions": observation["versions"],
                    "representation_sha256": observation["representation_sha256"],
                    "context_start": start, "context_text": text[start:end],
                    "handles": [{"id": key, "locator": loc} for key, loc in handles.items()],
                }
                request = {"operation": EXTRACT, "version": VERSION, "scope": self.scope, "view": view,
                           "allowed_kinds": self.policy["allowed_unit_kinds"], "max_candidates": count,
                           "max_spans": self.limits["spans_per_unit"]}
                response, attempt, issue = self.semantic(self.generator, index, f"chunk-{chunk}", request,
                                                         reserve=count)
                if response is None:
                    self.gaps.add((index, issue))
                    continue
                if response["coverage"] != "assessed":
                    self.gaps.add((index, response["issue"]))
                for offset, candidate in enumerate(response["candidates"]):
                    self.review_candidate(index, candidate, observation, view, text, handles, attempt,
                                          len(response["candidates"]) - offset - 1)
        except Rejected as error:
            if error.code != "E_VIEW_LIMIT":
                raise
            self.gaps.add((index, "evidence-view-limit"))

    def review_candidate(self, index, candidate, observation, view, text, handles, attempt, reserve):
        context_sha = sha(encode(view))
        revision = revision_id(candidate, observation["id"], context_sha)
        if revision in self.revisions:
            return
        references = candidate["evidence_handles"]
        locations = [handles[handle] for handle in references]
        preimage = duplicate_preimage(candidate, self.rows[index]["source_id"], observation, locations)
        key = sha(preimage)
        record = {"revision": revision, "observation_id": observation["id"], "context_sha256": context_sha,
                  "generator_attempt": attempt, "evidence_handles": references, "verification": None,
                  "disposition": "withheld", "issue": None}
        self.revisions[revision] = record
        for handle, location in zip(references, locations):
            excerpt = span(text, location).encode("utf-8")
            self.evidence.setdefault(handle, {"id": handle, "observation_id": observation["id"],
                                             "locator": location, "excerpt_sha256": sha(excerpt),
                                             "excerpt_bytes": len(excerpt), "excerpt": None})
        if key in self.keys:
            require(self.keys[key] == preimage, "E_IDENTITY_COLLISION")
            record["disposition"] = "duplicate"
            return
        keep_excerpts = (not observation["evidence_ref"] and
                         self.policy["evidence_retention"] == "minimal-permitted-excerpt")
        extra = sum(self.evidence[h]["excerpt_bytes"] for h in references
                    if keep_excerpts and self.evidence[h]["excerpt"] is None)
        retained = sum(item["excerpt_bytes"] for item in self.evidence.values() if item["excerpt"] is not None)
        if retained + extra > self.limits["retained_bytes"]:
            record["issue"] = "retained-evidence-limit"
            self.gaps.add((index, record["issue"]))
            return

        request = {"operation": VERIFY, "version": VERSION, "scope": self.scope, "revision": revision,
                   "candidate": candidate, "view": view, "criteria": "source-fidelity-v1"}
        verdict, verification_attempt, issue = self.semantic(self.verifier, index, revision, request, reserve=reserve)
        if verdict:
            record["verification"] = {"attempt": verification_attempt, "verdict": verdict}
            issue = None if verdict["decision"] == "supported" else verdict["decision"]
        if issue:
            record["issue"] = issue
            self.gaps.add((index, issue))
            return
        self.keys[key] = preimage
        record["disposition"] = "accepted"
        if keep_excerpts:
            for handle, location in zip(references, locations):
                self.evidence[handle]["excerpt"] = span(text, location)
        unit_id = unit_occurrence(self.context["execution_id"], revision)
        self.views[unit_id] = view
        self.units.append({**candidate, "unit_id": unit_id, "unit_key": key, "revision": revision,
                           "extracted_at": utc_now(), "validation_status": "pending_technical_validation"})

    def compare(self):
        if len(self.units) < 2:
            return
        group = []
        remaining = self.limits["evidence_view_bytes"]
        for unit in self.units:
            view = self.views[unit["unit_id"]]
            size = len(view["context_text"].encode("utf-8"))
            if size <= remaining:
                group.append({"unit_id": unit["unit_id"], "candidate": candidate_from(unit), "view": view})
                remaining -= size
        self.comparison = empty_comparison("unavailable")
        if len(group) < 2:
            self.gaps.add((None, "conflict-coverage-incomplete"))
            return
        request = {"operation": COMPARE, "version": VERSION, "scope": self.scope, "units": group}
        response, attempt, issue = self.semantic(self.generator, None, "conflict-scan", request)
        if issue:
            self.gaps.add((None, "conflict-coverage-incomplete"))
            return
        coverage = "full" if response["coverage"] == "full" and len(group) == len(self.units) else "partial"
        if coverage == "partial":
            self.gaps.add((None, "conflict-coverage-incomplete"))
        flags = response["flags"]
        corroborated = set()
        review_attempt = None
        if flags:
            review, review_attempt, _ = self.semantic(self.verifier, None, "conflict-review", request)
            if review:
                corroborated = {_conflict_signature(flag) for flag in review["flags"]}
        reviewed = [{**flag, "review": "corroborated" if _conflict_signature(flag) in corroborated else "pending"}
                    for flag in flags]
        if any(flag["review"] == "pending" for flag in reviewed):
            self.gaps.add((None, "conflict-review-pending"))
        self.comparison = {"coverage": coverage, "attempt": attempt, "review_attempt": review_attempt,
                           "compared_unit_ids": [entry["unit_id"] for entry in group], "flags": reviewed}

    def finalize(self):
        elapsed_ms = int((monotonic() - self.started_clock) * 1000)
        if elapsed_ms > self.limits["target_seconds"] * 1000:
            self.limitations.add((None, "duration-target-exceeded"))
        while True:
            batch = build_batch(self.assignment, self.context, elapsed_ms, self.attempts, self.observations,
                                self.versions, self.evidence, self.units, self.revisions, self.comparison,
                                self.gaps, self.limitations)
            encoded = encode(batch)
            if len(encoded) <= self.limits["artifact_bytes"]:
                break
            require(self.units, "E_ARTIFACT_LIMIT")
            removed = self.units.pop()
            record = self.revisions[removed["revision"]]
            record.update(disposition="withheld", issue="artifact-limit")
            self.views.pop(removed["unit_id"])
            index = next(obs["selection"] for obs in self.observations if obs["id"] == record["observation_id"])
            self.gaps.add((index, "artifact-limit"))
            used = {h for unit in self.units for h in unit["evidence_handles"]}
            for handle in set(removed["evidence_handles"]) - used:
                self.evidence[handle]["excerpt"] = None
            self.gaps.discard((None, "conflict-review-pending"))
            self.gaps.discard((None, "conflict-coverage-incomplete"))
            self.comparison = empty_comparison("unavailable" if len(self.units) >= 2 else "not-applicable")
            if len(self.units) >= 2:
                self.gaps.add((None, "conflict-coverage-incomplete"))

        validate_batch(batch, self.assignment, self.context, self.rows, self.bindings, root=self.root)
        self.journal.seal(encoded)
        self.journal.publish(encoded)
        return batch

    def run(self):
        require(len(encode(self.assignment)) < self.limits["artifact_bytes"], "E_ARTIFACT_LIMIT")
        self.journal.begin(self.assignment, self.context)
        with self.journal.lock():
            for name in ("payload.json", "intent.json"):
                try:
                    self.journal.read(name)
                except FileNotFoundError:
                    continue
                raise Rejected("E_ALREADY_FINALIZED")
            for index, (selection, row) in enumerate(zip(self.assignment["sources"], self.rows)):
                captured, issue = self.acquire(index, selection, row)
                if issue:
                    self.gaps.add((index, issue))
                    continue
                observation, text = captured
                self.observations.append(observation)
                comparison, pin_issue = version_disposition(observation, row["content_version"], selection.get("pin"))
                self.versions[index] = comparison
                if comparison == "changed":
                    self.limitations.add((index, "version-changed"))
                if not observation["discovery_byte_layer"]:
                    self.limitations.add((index, "exact-version-unknown"))
                if observation["transformation"] == "unknown":
                    self.limitations.add((index, "unknown-transformation"))
                if observation["coverage"] != "full":
                    self.gaps.add((index, "partial-representation"))
                if pin_issue:
                    self.gaps.add((index, pin_issue))
                else:
                    self.extract_source(index, text, observation)
            self.compare()
            return self.finalize()


def _occurrence(selection):
    return tuple(selection.get(key) for key in
                 ("catalog_path", "catalog_sha256", "discovery_execution_id", "source_id", "pin"))


def _conflict_signature(flag):
    return (frozenset(flag["unit_ids"]), frozenset(nfc(item) for item in flag["affected_conditions"]))


def _journal_attempts(journal):
    attempts = []
    for sequence in range(1, 145):
        try:
            dispatch = decode(journal.read(f"dispatch-{sequence:03}.json", 4096), 4096)
        except FileNotFoundError:
            break
        validate_type(dispatch, "attempt")
        require(dispatch["sequence"] == sequence and dispatch["status"] == "interrupted", "E_JOURNAL")
        try:
            result = decode(journal.read(f"result-{sequence:03}.json", 4096), 4096)
        except FileNotFoundError:
            attempts.append(dispatch)
            continue
        validate_type(result, "attempt")
        mutable = {"completed_at", "status", "issue", "response_sha256", "observed_bytes", "native_trace"}
        require(all(result[key] == dispatch[key] for key in dispatch.keys() - mutable), "E_JOURNAL")
        attempts.append(result)
    return attempts


def _recover(root, assignment_id, execution_id, originals, original_assignment, *, allow_seal):
    journal = Journal(root, assignment_id, execution_id)
    with journal.lock() as stream:
        saved = decode(stream.read(2097153), 2097152)
        require(isinstance(saved, dict) and set(saved) == {"assignment", "context"}, "E_CONTEXT")
        assignment, context = saved["assignment"], saved["context"]
        if original_assignment is not None:
            require(assignment == original_assignment, "E_ASSIGNMENT_BINDING")
        require(assignment["assignment_id"] == assignment_id and context["execution_id"] == execution_id,
                "E_CONTEXT")
        paths = {source["catalog_path"] for source in assignment["sources"]}
        rows, bindings = load_sources(root, assignment, {key: value for key, value in originals.items()
                                                        if key in paths})
        validate_context(context, assignment, bindings)
        limits = assignment["policy"]["limits"]
        attempts = _journal_attempts(journal)
        try:
            journal.read("intent.json", 256)
        except FileNotFoundError:
            require(allow_seal, "E_UNSEALED")
            try:
                encoded = journal.read("payload.json", limits["artifact_bytes"])
            except FileNotFoundError:
                # Any destination without a recorded intent is an uncertain collision.
                try:
                    read_workspace(root, journal.output, limits["artifact_bytes"])
                except FileNotFoundError:
                    pass
                else:
                    raise FileExistsError("Unbound extraction destination")
                gaps = {(index, "interrupted") for index in range(len(rows))} | {(None, "interrupted")}
                batch = build_batch(assignment, context, 0, attempts, [], {}, {}, [], {},
                                    empty_comparison(), gaps,
                                    {(None, "native-telemetry-unavailable"), (None, "interrupted")})
                validate_batch(batch, assignment, context, rows, bindings, root=root)
                encoded = encode(batch)
                journal.seal(encoded)
            else:
                batch = decode(encoded, limits["artifact_bytes"])
                require(batch["attempts"] == attempts, "E_JOURNAL")
                validate_batch(batch, assignment, context, rows, bindings, root=root)
                journal.write("intent.json", encode({"batch_sha256": sha(encoded)}))
        else:
            encoded = journal.intended(limits["artifact_bytes"])
        batch = decode(encoded, limits["artifact_bytes"])
        require(batch["attempts"] == attempts and encode(batch) == encoded, "E_JOURNAL")
        validate_batch(batch, assignment, context, rows, bindings, root=root)
        if allow_seal:
            journal.publish(encoded)
        else:
            require(read_workspace(root, journal.output, limits["artifact_bytes"]) == encoded,
                    "E_INTENT")
        return batch


def recover(root, assignment, originals, execution_id):
    """Reconcile a sealed result or close an interrupted attempt without replaying calls."""
    return _recover(root, assignment["assignment_id"], execution_id, originals, assignment, allow_seal=True)
