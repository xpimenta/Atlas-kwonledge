"""Bounded A01 extraction from independently bound inputs to a verified batch."""

from copy import deepcopy
import re
from time import monotonic
from uuid import uuid4

from jsonschema import ValidationError

from ..research.execution import utc_now
from ..research.validation import normalize_url
from .acquisition import (
    AcquisitionIssue, authorized_capture, bind_capture, observation_view, observed_capture_bytes,
    observed_file_bytes, version_disposition, windows,
)
from .batch import accounting, observability, outcome, validate_batch, validate_context
from .contract import (
    COMPARE, EXTRACT, FIDELITY, VERIFY, MAX_RESPONSE_BYTES, VERSION, Rejected, artifact_path,
    bind_conflict, bind_verification, candidate_from, candidate_manifest, conflict_projection, conflict_signature,
    coverage_request, decode, duplicate_preimage, encode, generation_projection, permits_candidate_text,
    require, revision_id, scope_for, sha, span,
    unit_occurrence, validate_native_trace, validate_operation_input, validate_operation_output, validate_type,
    verification_projection, verification_request,
)
from .storage import Journal, load_sources, read_workspace
from .verification import RouteUnavailable, SemanticResponse, independent

MAX_ATTEMPT_RECORD_BYTES = 1490  # Includes up to three candidate digests on a generation result.


def empty_comparison(state="not-applicable"):
    return {"coverage": state, "attempt": None, "review_attempt": None, "compared_unit_ids": [], "flags": [],
            "scan_coverage": None, "review_projection": None}


def build_batch(assignment, context, elapsed_ms, attempts, observations, versions, evidence, units,
                revisions, comparison, gaps, limitations, traversal=()):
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
        "evidence": list(evidence.values()), "units": units, "candidate_revisions": list(revisions),
        "comparison": comparison, "coverage_gaps": issues_from(gaps), "limitations": issues_from(limitations),
        "traversal": list(traversal),
        "attempts": attempts, "attempt_observability": mode,
        "accounting": accounting(attempts, evidence.values()),
    }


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
                             originals=prior_originals or originals, original_assignment=None, allow_seal=False,
                             test_mode=test_mode)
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
        self.manifest = []
        self.traversal = []
        self.observations = []
        self.versions = {}
        self.evidence = {}
        self.units = []
        self.revisions = []
        self.seen_revisions = set()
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
            "verification_binding": request.get("binding"),
            "view_sha256": sha(encode(request["view"])) if operation in (EXTRACT, VERIFY) else
            sha(encode(request["units"])) if operation == COMPARE else None,
            "started_at": utc_now(), "completed_at": None, "status": "interrupted", "issue": "interrupted",
            "response_sha256": None, "projection_sha256": None, "observed_bytes": None,
            "observed_bytes_complete": False, "native_trace": None,
        }
        validate_type(attempt, "attempt")
        self.record_attempt("dispatch", attempt)
        self.attempts.append(attempt)
        return attempt

    def record_attempt(self, phase, record):
        name = f"{phase}-{record['sequence']:03}.json"
        data = encode(record)
        self.journal.write(name, data)
        self.manifest.append([name, sha(data)])
        self.journal.checkpoint({"records": self.manifest, "measurement": None})

    def finish_attempt(self, attempt, status, issue=None, digest=None, observed_bytes=None, native_trace=None,
                       projection=None, measurement_complete=False, candidates=None):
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
                     "response_sha256": digest, "observed_bytes": observed_bytes, "native_trace": native_trace,
                     "observed_bytes_complete": measurement_complete,
                     "projection_sha256": sha(encode(projection)) if projection is not None else None}
        if candidates is not None:
            completed["candidate_manifest"] = candidates
        validate_type(completed, "attempt")
        self.record_attempt("result", completed)
        attempt.update(completed)

    def acquire(self, index, selection, row):
        method = "authorized-evidence" if "evidence_ref" in selection else "public-fetch"
        limits = self.limits
        url = normalize_url(row["verified_url"])
        if method == "public-fetch":
            if self.public is None:
                return None, "unavailable"
            try:
                self.public.authorize(url)
            except AcquisitionIssue as error:
                return None, error.code
        for retry in range(2 if method == "public-fetch" else 1):
            counts = accounting(self.attempts, ())
            if counts["acquisition_attempts"] >= limits["acquisition_attempts"]:
                return None, "acquisition-limit"
            remaining = limits["observed_bytes"] - counts["observed_bytes"]
            if remaining <= 0 or counts["unmeasured_acquisitions"]:
                return None, "observed-byte-limit"
            ref = selection.get("evidence_ref")
            request = {"method": method, "source_id": row["source_id"], "url": url,
                       "evidence_ref": ref, "remaining_observed_bytes": remaining}
            attempt = self.start_attempt("acquire", index, "source-capture", retry,
                                         "authorized-file" if ref else self.public.tool, request)
            measured = None
            measurement_complete = False
            issue = None
            result = None
            recovered_at = None
            try:
                if ref:
                    maximum = remaining * 6 + 16384
                    data = read_workspace(self.root, ref["path"], maximum)
                    measured = observed_file_bytes(data, maximum)
                    measurement_complete = True
                else:
                    result = self.public.fetch(url, remaining, self.public.authorize)
                    measured, measurement_complete = observed_capture_bytes(result)
            except AcquisitionIssue as error:
                issue = error.code
                measured = error.observed_bytes
                measurement_complete = measured is not None
            except FileNotFoundError:
                issue = "unavailable"
                if ref:
                    measured = 0
                    measurement_complete = True
            except OSError:
                issue = "unavailable"
            except Rejected as error:
                issue = "observed-byte-limit" if error.code in {"E_OBSERVED_LIMIT", "E_FILE_SIZE"} else "invalid-capture"
            except (ValueError, ValidationError, TypeError, RecursionError):
                issue = "invalid-capture"
            self.journal.checkpoint({"records": self.manifest, "measurement": {
                "sequence": attempt["sequence"], "observed_bytes": measured, "complete": measurement_complete,
            }})
            captured = None
            if measured is not None and measured > remaining:
                issue = "observed-byte-limit"
            if issue is None:
                try:
                    require(measurement_complete, "E_CAPTURE")
                    if ref:
                        result = authorized_capture(data, ref, row["source_id"], remaining)
                        recovered_at = utc_now()
                    captured = bind_capture(index, selection, row, method, result, remaining,
                                            self.context["started_at"], public=self.public, recovered_at=recovered_at)
                except AcquisitionIssue as error:
                    issue = error.code
                except Rejected as error:
                    issue = "observed-byte-limit" if error.code == "E_OBSERVED_LIMIT" else "invalid-capture"
                except (ValueError, ValidationError, TypeError, RecursionError):
                    issue = "invalid-capture"
            if captured is not None:
                self.finish_attempt(attempt, "succeeded", digest=captured[0]["representation_sha256"],
                                    observed_bytes=measured,
                                    measurement_complete=True,
                                    native_trace=None if ref else result.native_trace)
                return captured, None
            self.finish_attempt(attempt, "unavailable" if issue == "unavailable" else "rejected", issue,
                                observed_bytes=measured, measurement_complete=measurement_complete)
            if issue != "transient":
                return None, issue
        return None, issue

    def initial_remaining(self):
        counts = accounting(self.attempts, ())
        return min(self.limits["initial_calls"] - counts["initial_calls"],
                   self.limits["total_calls"] - counts["semantic_calls"])

    def semantic(self, route, index, logical_id, request, *, reserve=0):
        operation = request["operation"]
        if route is None:
            return None, None, "verifier-unavailable" if operation == VERIFY else "unavailable"

        issue = "semantic-limit"
        for retry in range(1 + self.limits["retries_per_operation"]):
            counts = accounting(self.attempts, ())
            # Keep the last retry slot for mandatory verification. Optional
            # comparison runs after source verification and follows the same cap.
            priority = int(operation != VERIFY and retry > 0)
            if counts["semantic_calls"] + reserve + priority >= self.limits["total_calls"]:
                break
            if (retry and counts["total_retries"] + priority >= self.limits["total_retries"]
                    or not retry and self.initial_remaining() <= reserve):
                break
            execution_id, sequence = self.context["execution_id"], len(self.attempts) + 1
            bound = request
            if operation == VERIFY:
                bound = bind_verification(request, execution_id, sequence)
            elif operation == COMPARE:
                bound = bind_conflict(request, execution_id, sequence,
                                      "scan" if logical_id == "conflict-scan" else "corroboration")
            try:
                validate_operation_input(bound, self.limits)
                encoded = encode(bound)
            except (ValueError, ValidationError):
                return None, None, "evidence-view-limit"
            attempt = self.start_attempt(operation, index, logical_id, retry, route.route_id, bound)
            native_trace = None
            try:
                raw = route.invoke(self.prompts[operation], encoded, MAX_RESPONSE_BYTES)
                if isinstance(raw, SemanticResponse):
                    native_trace, raw = raw.native_trace, raw.payload
                response = decode(raw, MAX_RESPONSE_BYTES)
                validate_operation_output(bound, response)
            except (RouteUnavailable, TimeoutError, ConnectionError):
                issue = "verifier-unavailable" if operation == VERIFY else "unavailable"
                self.finish_attempt(attempt, "unavailable", issue)
            except (ValueError, ValidationError, TypeError, RecursionError):
                issue = "invalid-response"
                self.finish_attempt(attempt, "rejected", issue, native_trace=native_trace)
            else:
                candidates = None
                if operation == EXTRACT:
                    candidates = candidate_manifest(bound, response)
                    projection = {**generation_projection(bound, response), "core": bound["view"]["core"],
                                  "candidate_manifest": candidates}
                elif operation == VERIFY:
                    projection = verification_projection(response)
                else:
                    projection = conflict_projection(bound, response)
                self.finish_attempt(attempt, "succeeded", digest=sha(raw), native_trace=native_trace,
                                    projection=projection, candidates=candidates)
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
            planned = list(windows(text, self.limits["excerpt_bytes"], self.limits["evidence_view_bytes"]))
            traversal = {"observation_id": observation["id"], "planned_count": len(planned),
                         "plan_sha256": sha(encode([record[2] for record in planned])), "windows": []}
            self.traversal.append(traversal)
            for chunk, planned_window in enumerate(planned):
                _, _, core, _, adjacent = planned_window
                count = min(3, self.limits["accepted_units"] - len(self.units),
                            120 - len(self.revisions), self.initial_remaining() - 1)
                if count <= 0:
                    issue = "unit-limit" if len(self.units) >= self.limits["accepted_units"] else "semantic-limit"
                    self.gaps.add((index, issue))
                    return
                window = {"core": core, "attempt": None, "status": "gap", "generation": None, "review": None,
                          "covered_handles": []}
                traversal["windows"].append(window)
                view = observation_view(observation, self.rows[index]["source_id"], text, planned_window)
                handles = {handle["id"]: handle["locator"] for handle in view["handles"]}
                request = {"operation": EXTRACT, "version": VERSION, "scope": self.scope, "view": view,
                           "allowed_kinds": self.policy["allowed_unit_kinds"], "max_candidates": count,
                           "max_spans": self.limits["spans_per_unit"]}
                response, attempt, issue = self.semantic(self.generator, index, f"chunk-{chunk}", request,
                                                         reserve=count)
                if response is None:
                    self.gaps.add((index, issue))
                    continue
                window.update(attempt=attempt, generation=generation_projection(request, response))
                for offset, candidate in enumerate(response["candidates"]):
                    self.review_candidate(index, candidate, observation, view, text, handles, attempt,
                                          len(response["candidates"]) - offset - 1)
                proposals = [candidate_from(unit) for unit in self.units
                             if set(unit["evidence_handles"]) <= handles.keys()]
                window["covered_handles"] = sorted({handle for candidate in proposals
                                                    for handle in candidate["evidence_handles"]})
                withheld = any(record["generator_attempt"] == attempt and record["disposition"] == "withheld"
                               for record in self.revisions)
                if response["coverage"] != "assessed":
                    self.gaps.add((index, response["issue"]))
                elif not adjacent:
                    self.gaps.add((index, "evidence-view-limit"))
                elif len(response["candidates"]) == count:
                    self.gaps.add((index, "unassessed-content"))
                elif withheld:
                    continue
                else:
                    request = coverage_request(self.scope, view, proposals)
                    review, sequence, issue = self.semantic(self.verifier, index, f"exclusion-{chunk}", request)
                    if review is not None:
                        window["review"] = {"attempt": sequence, "verdict": verification_projection(review)}
                    if review and review["decision"] == "supported":
                        window["status"] = "assessed" if proposals else "excluded"
                    else:
                        self.gaps.add((index, issue or "unassessed-content"))
        except Rejected as error:
            if error.code != "E_VIEW_LIMIT":
                raise
            self.gaps.add((index, "evidence-view-limit"))

    def verify(self, index, candidate, view, criteria, *, reserve, logical_id):
        request = verification_request(self.scope, candidate, view, criteria)
        return self.semantic(self.verifier, index, logical_id, request, reserve=reserve)

    def review_candidate(self, index, candidate, observation, view, text, handles, attempt, reserve):
        context_sha = sha(encode(view))
        revision = revision_id(candidate, observation["id"], context_sha)
        references = candidate["evidence_handles"]
        locations = [handles[handle] for handle in references]
        preimage = duplicate_preimage(candidate, self.rows[index]["source_id"], observation, locations)
        key = sha(preimage)
        record = {"revision": revision, "observation_id": observation["id"], "context_sha256": context_sha,
                  "generator_attempt": attempt, "evidence_handles": references, "verification": None,
                  "disposition": "withheld", "issue": None}
        self.revisions.append(record)
        for handle, location in zip(references, locations):
            excerpt = span(text, location).encode("utf-8")
            self.evidence.setdefault(handle, {"id": handle, "observation_id": observation["id"],
                                             "locator": location, "excerpt_sha256": sha(excerpt),
                                             "excerpt_bytes": len(excerpt), "excerpt": None})
        if revision in self.seen_revisions:
            record["disposition"] = "duplicate"
            return
        self.seen_revisions.add(revision)
        if not permits_candidate_text(candidate, text):
            record["issue"] = "policy-unresolved"
            self.gaps.add((index, record["issue"]))
            return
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

        verdict, verification_attempt, issue = self.verify(index, candidate, view, FIDELITY, reserve=reserve,
                                                           logical_id=revision)
        if verdict:
            record["verification"] = {"attempt": verification_attempt, "verdict": verification_projection(verdict)}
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
        scan = conflict_projection(request, response)
        flags = scan["flags"]
        corroborated = set()
        review_attempt = None
        review_projection = None
        if flags:
            review, review_attempt, _ = self.semantic(self.verifier, None, "conflict-review", request)
            if review:
                review_projection = conflict_projection(request, review)
                del review_projection["compared_unit_ids"]
                del review_projection["binding"]  # Stored on the matching attempt.
                corroborated = {conflict_signature(flag) for flag in review_projection["flags"]}
        reviewed = [{**flag, "review": "corroborated" if conflict_signature(flag) in corroborated else "pending"}
                    for flag in flags]
        if any(flag["review"] == "pending" for flag in reviewed):
            self.gaps.add((None, "conflict-review-pending"))
        self.comparison = {"coverage": coverage, "attempt": attempt, "review_attempt": review_attempt,
                           "compared_unit_ids": scan["compared_unit_ids"], "flags": reviewed,
                           "scan_coverage": scan["coverage"], "review_projection": review_projection}

    def finalize(self):
        elapsed_ms = int((monotonic() - self.started_clock) * 1000)
        if elapsed_ms > self.limits["target_seconds"] * 1000:
            self.limitations.add((None, "duration-target-exceeded"))
        def artifact(units):
            retained = {unit["revision"] for unit in units}
            used = {handle for unit in units for handle in unit["evidence_handles"]}
            evidence = {key: record if key in used else {**record, "excerpt": None}
                        for key, record in self.evidence.items()}
            revisions = []
            gaps = self.gaps.copy()
            for record in self.revisions:
                if record["disposition"] == "accepted" and record["revision"] not in retained:
                    index = self.attempts[record["generator_attempt"] - 1]["selection"]
                    gaps.add((index, "artifact-limit"))
                    record = {**record, "disposition": "withheld", "issue": "artifact-limit"}
                revisions.append(record)
            return build_batch(self.assignment, self.context, elapsed_ms, self.attempts, self.observations,
                               self.versions, evidence, units, revisions, self.comparison,
                               gaps, self.limitations, self.traversal)

        batch = artifact(self.units)
        if len(encode(batch)) > self.limits["artifact_bytes"]:
            selected = []
            batch = artifact(selected)
            for unit in sorted(self.units, key=lambda u: (len(encode(u)), u["unit_key"], u["revision"])):
                trial = artifact([*selected, unit])
                if len(encode(trial)) <= self.limits["artifact_bytes"]:
                    selected.append(unit)
                    batch = trial
        encoded = encode(batch)

        validate_batch(batch, self.assignment, self.context, self.rows, self.bindings, root=self.root)
        attempts, progress = _journal_attempts(self.journal)
        require(attempts == batch["attempts"] and "prepared_sha256" not in progress, "E_JOURNAL")
        self.journal.checkpoint({**progress, "prepared_sha256": sha(encoded)})
        self.journal.seal(encoded)
        self.journal.publish(encoded)
        return batch

    def preflight(self):
        baseline = diagnostic_batch(self.assignment, self.context, [], "interrupted")
        envelope = len(encode(baseline)) + 256
        records = self.limits["total_calls"] + self.limits["acquisition_attempts"]
        require(envelope + records * MAX_ATTEMPT_RECORD_BYTES <= self.limits["artifact_bytes"], "E_ARTIFACT_LIMIT")

    def run(self):
        self.preflight()
        self.journal.write("owner.lock", b"")
        with self.journal.lock():
            self.journal.begin(self.assignment, self.context)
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


def diagnostic_batch(assignment, context, attempts, issue):
    gaps = {(index, issue) for index in range(len(assignment["sources"]))} | {(None, issue)}
    return build_batch(assignment, context, 0, attempts, [], {}, {}, [], [],
                       empty_comparison(), gaps, {(None, issue)})


def _journal_attempts(journal):
    inventory = journal.inventory()
    fixed = {"owner.lock", "context.json", "progress.json", "payload.json", "intent.json"}
    records = {name for name in inventory if re.fullmatch(r"(?:dispatch|result)-[0-9]{3}\.json", name)}
    temporary = {name for name in inventory if re.fullmatch(r"\.(?:catalog|progress)-[0-9a-f]{32}\.tmp", name)}
    require(inventory <= fixed | records | temporary and
            {"owner.lock", "context.json", "progress.json"} <= inventory, "E_JOURNAL")
    state = decode(journal.read("progress.json", 32768), 32768)
    require(isinstance(state, dict) and set(state) in (
        {"records", "measurement"}, {"records", "measurement", "prepared_sha256"}), "E_JOURNAL")
    if "prepared_sha256" in state:
        validate_type(state["prepared_sha256"], "digest")
    manifest, measurement = state["records"], state["measurement"]
    require(isinstance(manifest, list) and len(manifest) <= 288, "E_JOURNAL")
    for offset, entry in enumerate(manifest):
        sequence = offset // 2 + 1
        phase = "result" if offset % 2 else "dispatch"
        require(isinstance(entry, list) and len(entry) == 2 and
                entry[0] == f"{phase}-{sequence:03}.json" and entry[0] in records, "E_JOURNAL")
        require(sha(journal.read(entry[0], 4096)) == entry[1], "E_JOURNAL")
    pending = records - {item[0] for item in manifest}
    phase = "result" if len(manifest) % 2 else "dispatch"
    require(not pending or pending == {f"{phase}-{len(manifest) // 2 + 1:03}.json"}, "E_JOURNAL")
    require(len(records) <= 288, "E_JOURNAL")
    if measurement is not None:
        require(isinstance(measurement, dict) and set(measurement) == {"sequence", "observed_bytes", "complete"}
                and len(manifest) % 2 == 1 and measurement["sequence"] == len(manifest) // 2 + 1
                and type(measurement["complete"]) is bool
                and (not measurement["complete"] or measurement["observed_bytes"] is not None)
                and (measurement["observed_bytes"] is None or
                     type(measurement["observed_bytes"]) is int and 0 <= measurement["observed_bytes"] < 2**63),
                "E_JOURNAL")
    attempts = []
    for sequence in range(1, (len(records) + 1) // 2 + 1):
        dispatch = decode(journal.read(f"dispatch-{sequence:03}.json", 4096), 4096)
        validate_type(dispatch, "attempt")
        require(dispatch["sequence"] == sequence and dispatch["status"] == "interrupted" and
                dispatch["completed_at"] is None and dispatch["issue"] == "interrupted" and
                not dispatch["observed_bytes_complete"] and "candidate_manifest" not in dispatch and
                all(dispatch[field] is None for field in ("observed_bytes", "response_sha256",
                                                         "projection_sha256", "native_trace")), "E_JOURNAL")
        observed = measurement if measurement and measurement["sequence"] == sequence else None
        require(observed is None or dispatch["operation"] == "acquire", "E_JOURNAL")
        try:
            result = decode(journal.read(f"result-{sequence:03}.json", 4096), 4096)
        except FileNotFoundError:
            attempts.append({**dispatch, "observed_bytes": observed["observed_bytes"] if observed else None,
                             "observed_bytes_complete": observed["complete"] if observed else False})
            break
        validate_type(result, "attempt")
        mutable = {"completed_at", "status", "issue", "response_sha256", "observed_bytes", "native_trace",
                   "projection_sha256", "observed_bytes_complete", "candidate_manifest"}
        require(result["status"] != "interrupted" and
                all(result[key] == dispatch[key] for key in dispatch.keys() - mutable) and
                (observed is None or result["observed_bytes"] == observed["observed_bytes"] and
                 result["observed_bytes_complete"] == observed["complete"]), "E_JOURNAL")
        attempts.append(result)
    return attempts, state


def _recover(root, assignment_id, execution_id, originals, original_assignment, *, allow_seal, test_mode):
    journal = Journal(root, assignment_id, execution_id)
    with journal.lock():
        saved = decode(journal.read("context.json"), 2097152)
        require(isinstance(saved, dict) and set(saved) == {"assignment", "context"}, "E_CONTEXT")
        assignment, context = saved["assignment"], saved["context"]
        require(context["test_mode"] == test_mode, "E_TEST_MODE")
        if original_assignment is not None:
            require(assignment == original_assignment, "E_ASSIGNMENT_BINDING")
        require(assignment["assignment_id"] == assignment_id and context["execution_id"] == execution_id,
                "E_CONTEXT")
        paths = {source["catalog_path"] for source in assignment["sources"]}
        rows, bindings = load_sources(root, assignment, {key: value for key, value in originals.items()
                                                        if key in paths})
        validate_context(context, assignment, bindings)
        limits = assignment["policy"]["limits"]
        attempts, progress = _journal_attempts(journal)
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
                batch = diagnostic_batch(assignment, context, attempts, "interrupted")
                validate_batch(batch, assignment, context, rows, bindings, root=root)
                encoded = encode(batch)
                progress = {**progress, "prepared_sha256": sha(encoded)}
                journal.checkpoint(progress)
                journal.seal(encoded)
            else:
                batch = decode(encoded, limits["artifact_bytes"])
                require(batch["attempts"] == attempts and encode(batch) == encoded, "E_JOURNAL")
                validate_batch(batch, assignment, context, rows, bindings, root=root)
                require(progress.get("prepared_sha256") == sha(encoded), "E_INTENT")
                journal.write("intent.json", encode({"batch_sha256": sha(encoded)}))
        else:
            encoded = journal.intended(limits["artifact_bytes"])
        batch = decode(encoded, limits["artifact_bytes"])
        require(batch["attempts"] == attempts and encode(batch) == encoded, "E_JOURNAL")
        validate_batch(batch, assignment, context, rows, bindings, root=root)
        require(progress.get("prepared_sha256") == sha(encoded), "E_INTENT")
        if allow_seal:
            journal.publish(encoded)
        else:
            require(read_workspace(root, journal.output, limits["artifact_bytes"]) == encoded,
                    "E_INTENT")
        return batch


def recover(root, assignment, originals, execution_id, *, test_mode=False):
    """Reconcile a sealed result or close an interrupted attempt without replaying calls."""
    return _recover(root, assignment["assignment_id"], execution_id, originals, assignment,
                    allow_seal=True, test_mode=test_mode)
