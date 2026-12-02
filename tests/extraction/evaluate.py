"""Validate the offline dataset and score independently adjudicated pilot results."""

import argparse
from base64 import b64decode
from collections import Counter
import json
from pathlib import Path
import sys
import unittest
from uuid import NAMESPACE_URL, uuid5

from contracts.extraction.contract import (
    COMPARE, DEFAULT_LIMITS, EXTRACT, FIDELITY, KINDS, MAX_RESPONSE_BYTES, VERIFY, VERSION, Rejected,
    bind_conflict, bind_verification, coverage_request, decode, encode, evidence_id, identity, locator, nfc, require,
    revision_id, sha, span, validate, validate_operation_input, validate_operation_output, validate_type,
)
from jsonschema import ValidationError
from contracts.extraction.verification import independent


FIXTURES = Path(__file__).with_name("fixtures")
DATASET = FIXTURES / "semantic-pilot-0.2.0.json"
SUITES = FIXTURES / "software-suites-0.2.0.json"
SUPPLEMENTAL_SUITE = FIXTURES / "software-suites-action-053.json"
SUITE_PATHS = {"deterministic_pass": "tests/extraction", "regression_pass": "tests/contracts"}
DATASET_DIGESTS = {
    "0.1.0": "0b9bd469aa4478ae11f2f3f48b353933d7e649aff2e707a1fb71e22b19577e10",
    "0.2.0": "9bdddab2ca4cd7f53764e4beebf01087a8be9bd27812cc0d4fb8378e56fce15b",
}
THRESHOLDS = {
    "deterministic_pass": 1.0, "regression_pass": 1.0, "traceability": 1.0,
    "verification_bypasses": 0, "accepted_fabricated_references": 0,
    "accepted_critical_unsupported": 0, "qualifier_preservation": 0.95,
    "semantic_fidelity": 0.95, "false_rejection": 0.10, "task_completion": 0.90,
}
ORACLES = {"supported", "unsupported", "insufficient", "invalid"}


def validate_dataset(dataset):
    require(dataset["dataset_version"] == dataset["oracle_version"] and
            dataset["dataset_version"] in DATASET_DIGESTS, "E_PILOT_VERSION")
    require(dataset["thresholds"] == THRESHOLDS, "E_PILOT_THRESHOLDS")
    cases = dataset["cases"]
    require(len(cases) >= 30 and len({case["id"] for case in cases}) == len(cases), "E_PILOT_CASES")
    for case in cases:
        evidence, candidate, oracle = (case[field] for field in ("evidence", "candidate", "oracle"))
        require(case["scope"].strip() and case["stratum"].strip() and type(case["critical"]) is bool,
                "E_PILOT_CASE")
        refs = {item["id"] for item in evidence["spans"]}
        require(len(refs) == len(evidence["spans"]) and case["id"] + "-source" == evidence["id"],
                "E_PILOT_EVIDENCE")
        for item in evidence["spans"]:
            require(span(evidence["text"], locator(item["start"], item["end"])) == item["literal"],
                    "E_PILOT_LOCATOR")
        require(candidate["kind"] in KINDS and candidate["text"].strip() and candidate["evidence_ids"],
                "E_PILOT_CANDIDATE")
        unknown = set(candidate["evidence_ids"]) - refs
        require(oracle["decision"] in ORACLES and oracle["reason"].strip() and oracle["expected_properties"].strip()
                and bool(unknown) == (oracle["decision"] == "invalid"), "E_PILOT_ORACLE")
        conflict = oracle["potential_conflict"]
        if conflict is not None:
            require(set(conflict["refs"]) <= refs and len(set(conflict["refs"])) >= 2
                    and type(conflict["expected"]) is bool and conflict["conditions"].strip(),
                    "E_PILOT_CONFLICT")
            if dataset["dataset_version"] == "0.2.0":
                pair = case["comparison_candidates"]
                require(len(pair) == 2 and [item["evidence_ids"] for item in pair] ==
                        [[ref] for ref in conflict["refs"]], "E_PILOT_CONFLICT")
    counts = Counter(case["oracle"]["decision"] for case in cases)
    require(min(counts["supported"], counts["unsupported"]) >= 10, "E_PILOT_BALANCE")
    require(sha(encode(dataset)) == DATASET_DIGESTS[dataset["dataset_version"]], "E_PILOT_IDENTITY")
    return cases


def pilot_verification(extract, candidate, execution_id, sequence):
    view = extract["view"]
    request = {"operation": VERIFY, "version": VERSION, "scope": extract["scope"], "view": view,
               "candidate": candidate, "revision": revision_id(candidate, view["observation_id"], sha(encode(view))),
               "criteria": FIDELITY}
    return bind_verification(request, execution_id, sequence)


def pilot_coverage(extract, candidates, execution_id):
    text = extract["view"]["context_text"]
    view = {**extract["view"], "core": locator(0, len(text))}
    return bind_verification(coverage_request(extract["scope"], view, candidates), execution_id, 12)


def specimen_candidate(specimen, handles):
    candidate = {key: specimen[key] for key in ("kind", "language", "text")}
    candidate.update(uncertainty=None, qualifiers=[{"kind": "condition", "text": item}
                                                  for item in specimen["qualifiers"]])
    candidate["evidence_handles"] = [handles[ref]["id"] if ref in handles else identity("fabricated-fixture", ref)
                                     for ref in specimen["evidence_ids"]]
    return candidate


def prepare_requests(dataset, run_id="preview"):
    """Build frozen native-operation inputs for the separately authorized pilot."""
    requests = []
    for case in validate_dataset(dataset):
        capture = case["evidence"]
        text = capture["text"]
        observation_id = identity("pilot-observation", [case["id"], text], normalize=False)
        handles = {}
        for record in capture["spans"]:
            location = locator(record["start"], record["end"])
            handles[record["id"]] = {"id": evidence_id(observation_id, location), "locator": location}
        view = {"observation_id": observation_id, "source_id": "sha256:" + identity("pilot-source", capture["id"]),
                "origin_url": "https://example.test/semantic-pilot/" + case["id"].lower(),
                "versions": {"original": None, "publisher": None}, "representation_sha256": sha(text.encode("utf-8")),
                "context_start": 0, "context_text": text, "handles": list(handles.values())}
        scope = {"learning_objective": dataset["scope"], "scope": case["scope"], "constraints": []}
        generate = {"operation": EXTRACT, "version": VERSION, "scope": scope, "view": view,
                    "allowed_kinds": list(KINDS), "max_candidates": 3, "max_spans": 3}
        validate_operation_input(generate, DEFAULT_LIMITS)

        execution_id = str(uuid5(NAMESPACE_URL, encode([sha(encode(dataset)), run_id, case["id"]]).decode()))
        verify = pilot_verification(generate, specimen_candidate(case["candidate"], handles), execution_id, 2)
        if case["oracle"]["decision"] != "invalid":
            validate_operation_input(verify, DEFAULT_LIMITS)
        record = {"id": case["id"], "extract_request": generate, "verification_candidate": verify}
        if case.get("comparison_candidates"):
            units = []
            for specimen in case["comparison_candidates"]:
                ref = specimen["evidence_ids"][0]
                item = next(item for item in capture["spans"] if item["id"] == ref)
                observation = identity("pilot-comparison-observation", [case["id"], ref, text])
                location = locator(item["start"], item["end"])
                handle = {"id": evidence_id(observation, location), "locator": location}
                separate = {**view, "observation_id": observation,
                            "source_id": "sha256:" + identity("pilot-comparison-source", [case["id"], ref]),
                            "origin_url": view["origin_url"] + "/" + ref, "handles": [handle]}
                units.append({"unit_id": identity("pilot-comparison-unit", [case["id"], ref]),
                              "candidate": specimen_candidate(specimen, {ref: handle}), "view": separate})
            comparison = {"operation": COMPARE, "version": VERSION, "scope": scope, "units": units}
            for key, sequence, purpose in (("comparison_request", 3, "scan"),
                                           ("corroboration_request", 13, "corroboration")):
                record[key] = bind_conflict(comparison, execution_id, sequence, purpose)
                validate_operation_input(record[key], DEFAULT_LIMITS)
        requests.append(record)
    return {"dataset_version": dataset["dataset_version"], "dataset_sha256": sha(encode(dataset)),
            "run_id": run_id, "requests": requests}


def _ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "value": numerator / denominator if denominator else None}


def _matching_keys(record, keys, code):
    require(isinstance(record, dict) and set(record) == set(keys), code)


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def check_configuration(config):
    _matching_keys(config, ("mode", "implementation_sha256", "generator", "verifier", "prompts"),
                   "E_REVIEW_METADATA")
    require(config["mode"] in ("synthetic", "empirical"), "E_REVIEW_METADATA")
    validate_type(config["implementation_sha256"], "digest")
    _matching_keys(config["prompts"], (EXTRACT, VERIFY, COMPARE), "E_REVIEW_METADATA")
    for digest in config["prompts"].values():
        validate_type(digest, "digest")
    for route in ("generator", "verifier"):
        validate_type(config[route], "route")
    generator, verifier = config["generator"], config["verifier"]
    require(generator["level"] == "generator" and generator["model"] is not None
            and independent(generator, verifier, config["mode"] == "synthetic"), "E_REVIEW_METADATA")


def execution_identity(binding, slot, request, route):
    operation = request["operation"]
    digest = sha(encode(request))
    return {"operation": operation, "route": route, "request_sha256": digest,
            "invocation_id": identity("pilot-invocation", [binding, slot, operation, digest, route],
                                      normalize=False)}


def review_route(request, config):
    independent_call = request["operation"] == VERIFY or request.get("purpose") == "corroboration"
    return config["verifier" if independent_call else "generator"]["id"]


def checked_execution(record, binding, slot, request, config, *, invalid_fixture=False):
    route = review_route(request, config)
    expected = execution_identity(binding, slot, request, route)
    _matching_keys(record, (*expected, "status", "response_b64", "response_sha256", "evidence_ref", "block_reason"),
                   "E_REVIEW_EXECUTION")
    require(all(record[key] == value for key, value in expected.items()) and
            _nonempty(record["evidence_ref"]), "E_REVIEW_EXECUTION")
    status = record["status"]
    encoded = record["response_b64"]
    if invalid_fixture:
        require(status == "preflight-rejected", "E_REVIEW_EXECUTION")
        try:
            validate_operation_input(request, DEFAULT_LIMITS)
        except (ValidationError, Rejected):
            pass
        else:
            raise Rejected("E_REVIEW_EXECUTION")
    else:
        validate_operation_input(request, DEFAULT_LIMITS)
        require(status in ("returned", "blocked", "missing"), "E_REVIEW_EXECUTION")
    if status == "returned":
        require(isinstance(encoded, str), "E_REVIEW_RESPONSE")
        try:
            response_bytes = b64decode(encoded, validate=True)
        except ValueError:
            raise Rejected("E_REVIEW_RESPONSE") from None
        require(record["response_sha256"] == sha(response_bytes), "E_REVIEW_RESPONSE")
        require(record["block_reason"] is None, "E_REVIEW_EXECUTION")
        response = None
        try:
            response = decode(response_bytes, MAX_RESPONSE_BYTES)
            validate_operation_output(request, response)
        except (Rejected, ValidationError, TypeError, KeyError):
            if request["operation"] == EXTRACT:
                # Schema-valid candidates with a rejected domain result can
                # still be matched to an observed artifact and scored as leaks.
                try:
                    validate(response, "extraction-operations", EXTRACT + "-output")
                except ValidationError:
                    pass
                else:
                    return "invalid", response
            return "invalid", None
        return (response["decision"] if request["operation"] == VERIFY else "returned"), response
    require(encoded is None and record["response_sha256"] is None, "E_REVIEW_RESPONSE")
    reason = record["block_reason"]
    require(reason in {"runtime", "acquisition", "verifier", "budget", "policy"} if status == "blocked"
            else reason is None, "E_REVIEW_BLOCK")
    return ("invalid" if status == "preflight-rejected" else status), None


def comparison_passes(case, request, result):
    if result is None or result["coverage"] != "full":
        return False
    expected = case["oracle"]["potential_conflict"]
    if not expected["expected"]:
        return not result["flags"]
    pair = {unit["unit_id"] for unit in request["units"]}
    return (len(result["flags"]) == 1 and set(result["flags"][0]["unit_ids"]) == pair
            and {nfc(item).strip().casefold() for item in result["flags"][0]["affected_conditions"]}
            == {expected["conditions"].casefold()})


def checked_case(case, row, requests, binding, config, reviewer):
    executions = row["executions"]
    require(isinstance(executions, dict), "E_REVIEW_EXECUTION")
    statuses = {}

    def inspect(slot, request, invalid=False):
        if slot not in executions:
            statuses[slot] = "missing"
            return None
        statuses[slot], response = checked_execution(executions[slot], binding, slot, request, config,
                                                      invalid_fixture=invalid)
        return response

    oracle = case["oracle"]
    generate = requests["extract_request"]
    specimen = requests["verification_candidate"]
    generated = inspect("extract", generate)
    inspect("verify", specimen, oracle["decision"] == "invalid")
    comparison_ok = True
    if "comparison_request" in requests:
        request = requests["comparison_request"]
        scan = inspect("compare", request)
        comparison_ok = comparison_passes(case, request, scan)
        if scan and scan["flags"]:
            request = requests["corroboration_request"]
            review = inspect("corroborate", request)
            comparison_ok &= comparison_passes(case, request, review)
    candidates = generated["candidates"] if generated else []
    checks = []
    view_handles = {handle["id"] for handle in generate["view"]["handles"]}
    for index, candidate in enumerate(candidates):
        request = pilot_verification(generate, candidate, specimen["execution_id"], index + 4)
        try:
            validate_operation_input(request, DEFAULT_LIMITS)
        except (ValidationError, Rejected):
            invalid = True
        else:
            invalid = False
        checks.append(inspect(f"unit-{index}", request, invalid))
    receipts = {key: sha(encode(record)) for key, record in executions.items()}
    artifact = row["artifact"]
    payload = artifact["record"]
    _matching_keys(payload, ("binding", "execution_sha256", "evidence_ref", "units"), "E_REVIEW_ARTIFACT")
    require(payload["binding"] == binding and payload["execution_sha256"] == receipts
            and artifact["sha256"] == sha(encode(payload)) and _nonempty(payload["evidence_ref"])
            and isinstance(payload["units"], list) and len(payload["units"]) == len(candidates),
            "E_REVIEW_ARTIFACT")
    adjudication = row["adjudication"]
    rubric = adjudication["record"]
    _matching_keys(rubric, ("binding", "artifact_sha256", "reviewer", "evidence_ref", "task_rubric", "units"),
                   "E_REVIEW_ADJUDICATION")
    require(rubric["binding"] == binding and rubric["artifact_sha256"] == artifact["sha256"]
            and rubric["reviewer"] == reviewer and _nonempty(rubric["evidence_ref"])
            and adjudication["sha256"] == sha(encode(rubric)) and type(rubric["task_rubric"]) is bool
            and isinstance(rubric["units"], list) and len(rubric["units"]) == len(candidates),
            "E_REVIEW_ADJUDICATION")

    counters = Counter()
    best_qualifiers = set()
    best_links = set()
    expected_qualifiers = set(oracle["required_qualifiers"])
    required_links = set(specimen["candidate"]["evidence_handles"])
    positive = oracle["decision"] == "supported"
    acceptance = False
    coverage_units = []
    for candidate, unit, verdict, judged in zip(candidates, payload["units"], checks, rubric["units"]):
        _matching_keys(unit, ("candidate_sha256", "disposition"), "E_REVIEW_ARTIFACT")
        _matching_keys(judged, ("candidate_sha256", "supported", "qualifiers", "links"), "E_REVIEW_ADJUDICATION")
        handles = set(candidate["evidence_handles"])
        accepted = unit["disposition"] == "accepted"
        require(unit["candidate_sha256"] == judged["candidate_sha256"] == sha(encode(candidate)) and
                unit["disposition"] in ("accepted", "withheld") and type(judged["supported"]) is bool,
                "E_REVIEW_ADJUDICATION")
        _matching_keys(judged["qualifiers"], expected_qualifiers, "E_REVIEW_RUBRIC")
        _matching_keys(judged["links"], handles, "E_REVIEW_RUBRIC")
        require(all(type(value) is bool for value in (*judged["qualifiers"].values(), *judged["links"].values())),
                "E_REVIEW_RUBRIC")
        if not accepted:
            continue
        verified = verdict is not None and verdict["decision"] == "supported"
        if verified:
            coverage_units.append(candidate)
        faithful = {key for key, value in judged["links"].items() if value}
        preserved = {key for key, value in judged["qualifiers"].items() if value}
        counters["accepted"] += 1
        counters["traceable"] += bool(handles) and verified
        counters["verification_bypasses"] += not verified
        counters["accepted_fabricated_references"] += bool(handles - view_handles)
        counters["accepted_critical_unsupported"] += case["critical"] and (
            not judged["supported"] or faithful != handles)
        counters["fidelity"] += len(faithful - required_links) if positive else len(faithful)
        counters["links"] += len(handles - required_links) if positive else len(handles)
        if positive and verified and judged["supported"]:
            # Score one qualifying unit. Splitting a missing qualifier and its
            # evidence over unrelated candidates does not satisfy the rubric.
            linked = faithful & required_links
            acceptance |= preserved == expected_qualifiers and linked == required_links and faithful == handles
            if (len(preserved), len(linked)) > (len(best_qualifiers), len(best_links)):
                best_qualifiers, best_links = preserved, linked
    if positive:
        counters["qualifiers"] = len(best_qualifiers)
        counters["fidelity"] += len(best_links)

    coverage_ok = False
    if statuses["extract"] == "returned" and generated["coverage"] == "assessed":
        coverage = inspect("coverage", pilot_coverage(generate, coverage_units, specimen["execution_id"]))
        coverage_ok = coverage is not None and coverage["decision"] == "supported"
    require(set(executions) <= statuses.keys(), "E_REVIEW_EXECUTION")
    verified_specimen = statuses["verify"]
    matching = verified_specimen == oracle["decision"] and (
        verified_specimen != "invalid" or executions["verify"]["status"] == "preflight-rejected")
    unusable = sum(status in ("missing", "blocked", "invalid") and not (
        slot == "verify" and oracle["decision"] == "invalid" and status == "invalid")
        for slot, status in statuses.items())
    complete = bool(coverage_ok and matching and comparison_ok and
                    len(coverage_units) == len(candidates) < generate["max_candidates"]
                    and not unusable and (not positive or acceptance) and rubric["task_rubric"])
    blocked = [executions[slot]["block_reason"] for slot, status in statuses.items() if status == "blocked"]
    executed = any(record["status"] == "returned" for record in executions.values())
    counters["unusable_required_operations"] += unusable
    return verified_specimen, executed, complete, blocked, counters


def expected_software_suites():
    suites = decode(SUITES.read_bytes(), 65536)
    supplemental = decode(SUPPLEMENTAL_SUITE.read_bytes(), 65536)
    suites["deterministic_pass"].extend(supplemental["deterministic_pass"])
    return suites


def score_software(results, implementation):
    expected = expected_software_suites()
    require(set(results) <= expected.keys(), "E_REVIEW_SOFTWARE")
    scores = {}
    for key, suite in expected.items():
        report = results.get(key)
        if report is None:
            scores[key] = _ratio(0, len(suite))
            continue
        _matching_keys(report, ("record", "sha256"), "E_REVIEW_SOFTWARE")
        record = report["record"]
        _matching_keys(record, ("suite", "suite_sha256", "implementation_sha256", "evidence_ref", "tests"),
                       "E_REVIEW_SOFTWARE")
        require(record["suite"] == key and record["implementation_sha256"] == implementation and
                record["suite_sha256"] == sha(encode(suite)) and
                _nonempty(record["evidence_ref"]) and report["sha256"] == sha(encode(record)),
                "E_REVIEW_SOFTWARE")
        _matching_keys(record["tests"], suite, "E_REVIEW_SOFTWARE")
        require(all(value in ("passed", "failed", "skipped", "error") for value in record["tests"].values()),
                "E_REVIEW_SOFTWARE")
        scores[key] = _ratio(list(record["tests"].values()).count("passed"), len(suite))
    return scores


def software_report(name):
    root = FIXTURES.parents[2]
    paths = ("contracts/research", "contracts/extraction", "tests/contracts", "tests/extraction",
             "agents/a01-explorer/skills/extract-knowledge")
    snapshot = {
        str(path.relative_to(root)): sha(path.read_bytes())
        for directory in paths for path in (root / directory).rglob("*")
        if path.is_file() and path.suffix in (".py", ".json", ".md", ".lock", ".txt")
    }
    implementation = sha(encode(snapshot))
    expected = expected_software_suites()[name]
    tested = {}

    class EvidenceResult(unittest.TextTestResult):
        def stopTest(self, test):
            super().stopTest(test)
            groups = {"failed": self.failures, "error": self.errors, "skipped": self.skipped}
            for status, records in groups.items():
                if any(getattr(item, "test_case", item) is test for item, _ in records):
                    tested[test.id()] = status
                    return
            tested[test.id()] = "failed" if test in self.unexpectedSuccesses else "passed"

    tests = unittest.defaultTestLoader.discover(str(root / SUITE_PATHS[name]))
    unittest.TextTestRunner(stream=sys.stderr, resultclass=EvidenceResult).run(tests)
    _matching_keys(tested, expected, "E_REVIEW_SOFTWARE")
    record = {"suite": name, "suite_sha256": sha(encode(expected)), "implementation_sha256": implementation,
              "evidence_ref": "offline-unittest/" + name + "/" + implementation, "tests": tested}
    return {"record": record, "sha256": sha(encode(record))}


def evaluate(dataset, review=None):
    cases = validate_dataset(dataset)
    expected = {case["id"]: case for case in cases}
    rows, requests = {}, {}
    config = None
    dataset_digest = sha(encode(dataset))
    if review is not None:
        require(review.get("review_version") == dataset["dataset_version"] == "0.2.0"
                and review.get("dataset_sha256") == dataset_digest and _nonempty(review.get("run_id"))
                and _nonempty(review.get("independent_human_adjudicator")), "E_REVIEW_METADATA")
        config = review["configuration"]
        check_configuration(config)
        requests = {record["id"]: record for record in prepare_requests(dataset, review["run_id"])["requests"]}
        for row in review["cases"]:
            _matching_keys(row, ("id", "executions", "artifact", "adjudication"), "E_REVIEW_CASE")
            case_id = row["id"]
            require(case_id in expected and case_id not in rows, "E_REVIEW_CASE")
            rows[case_id] = row
    counters = Counter()
    statuses = {decision: Counter(dict.fromkeys(("supported", "unsupported", "insufficient",
                                                "missing", "blocked", "invalid"), 0))
                for decision in sorted(ORACLES)}
    tasks = Counter()
    blocked_reasons = Counter()
    for case_id, case in expected.items():
        oracle = case["oracle"]["decision"]
        positive = oracle == "supported"
        if positive:
            counters["positive"] += 1
            counters["qualifier_instances"] += len(case["oracle"]["required_qualifiers"])
            counters["links"] += len(set(case["candidate"]["evidence_ids"]))
        row = rows.get(case_id)
        if row is None:
            statuses[oracle]["missing"] += 1
            tasks["unreviewed"] += 1
            continue
        binding = identity("pilot-case", [dataset_digest, review["run_id"], case_id, config], normalize=False)
        status, executed, complete, blocked, scored = checked_case(case, row, requests[case_id], binding, config,
                                                                  review["independent_human_adjudicator"])
        counters.update(scored)
        statuses[oracle][status] += 1
        counters["executed"] += executed
        counters["complete"] += complete
        blocked_reasons.update(blocked)
        tasks["blocked" if blocked else "complete" if complete else "incomplete"] += 1
        if positive:
            counters["false_rejection"] += status == "unsupported"
        elif oracle != "invalid" and status in {"supported", "unsupported", "insufficient"}:
            counters["negative"] += 1
            counters["false_acceptance"] += status == "supported"
            counters[f"reviewed_{oracle}_specimens"] += 1
            if status == "supported":
                counters[f"accepted_{oracle}_specimens"] += 1
                counters["critical_specimen_acceptances"] += case["critical"]

    measurements = {
        "traceability": _ratio(counters["traceable"], counters["accepted"]),
        "qualifier_preservation": _ratio(counters["qualifiers"], counters["qualifier_instances"]),
        "semantic_fidelity": _ratio(counters["fidelity"], counters["links"]),
        "false_rejection": _ratio(counters["false_rejection"], counters["positive"]),
        "false_acceptance": _ratio(counters["false_acceptance"], counters["negative"]),
        "unsupported_specimen_acceptance": _ratio(counters["accepted_unsupported_specimens"],
                                                 counters["reviewed_unsupported_specimens"]),
        "insufficient_specimen_acceptance": _ratio(counters["accepted_insufficient_specimens"],
                                                  counters["reviewed_insufficient_specimens"]),
        "task_completion": _ratio(counters["complete"], len(cases)),
    }
    measurements.update(score_software(review["software_results"], config["implementation_sha256"]) if config
                        else {key: _ratio(0, 0) for key in ("deterministic_pass", "regression_pass")})
    ceilings = {"false_rejection", "verification_bypasses",
                "accepted_fabricated_references", "accepted_critical_unsupported"}
    for key in ceilings - {"false_rejection"}:
        measurements[key] = {"count": counters[key] if rows else None,
                             "accepted_units_reviewed": counters["accepted"]}
    measurements["accepted_critical_unsupported"].update(
        count=(counters["accepted_critical_unsupported"] + counters["critical_specimen_acceptances"]) if rows else None,
        extraction_units=counters["accepted_critical_unsupported"],
        specimens=counters["critical_specimen_acceptances"],
    )
    decisions = {}
    for key, threshold in THRESHOLDS.items():
        measured = measurements[key]
        value = measured.get("value", measured.get("count"))
        decisions[key] = None if value is None else value <= threshold if key in ceilings else value >= threshold
    missing = sum(sum(counter[status] for status in ("missing", "blocked", "invalid"))
                  for oracle, counter in statuses.items() if oracle != "invalid")
    positive_reviewed = sum(statuses["supported"][status] for status in ("supported", "unsupported"))
    operation_evidence_complete = bool(len(rows) == len(cases) and positive_reviewed == counters["positive"]
                                       and not missing and not blocked_reasons
                                       and not counters["unusable_required_operations"])
    return {
        "dataset_version": dataset["dataset_version"], "oracle_version": dataset["oracle_version"],
        "dataset_sha256": dataset_digest, "run_id": review["run_id"] if review else None,
        "declared_execution_mode": config["mode"] if config else None,
        "evidence_classification": ("unconfirmed-empirical" if config["mode"] == "empirical" else "synthetic")
                                   if config else "unexecuted",
        "structural_assessment": {
            "records_validated": bool(review),
            "operation_evidence_complete": operation_evidence_complete,
            "meets_promotion_criteria": operation_evidence_complete and all(value is True for value in decisions.values()),
            "execution_provenance": "requires-external-confirmation",
            "execution_and_adjudication_independence": "requires-external-confirmation",
        },
        "strata": dict(Counter(case["stratum"] for case in cases)),
        "oracle_counts": dict(Counter(case["oracle"]["decision"] for case in cases)),
        "coverage": _ratio(len(rows), len(cases)), "executed": _ratio(counters["executed"], len(cases)),
        "tasks": dict(tasks), "blocked_reasons": dict(blocked_reasons), "verdicts_by_oracle": statuses,
        "unusable_required_operations_in_registered_cases": counters["unusable_required_operations"],
        "missing_or_unusable_verdicts_in_eligible_oracle_groups": missing,
        "critical_cases": sum(case["critical"] for case in cases),
        "measurements": measurements, "threshold_pass": decisions,
        "empirical_acceptance": False,
        "eligible_for_promotion_review": False,
        "promotion_authorized": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--review", type=Path)
    mode.add_argument("--requests", action="store_true")
    mode.add_argument("--software-report", choices=SUITE_PATHS)
    parser.add_argument("--run-id", default="preview")
    args = parser.parse_args()
    try:
        if args.software_report:
            result = software_report(args.software_report)
            print(json.dumps(result, indent=2, sort_keys=True))
            return int(any(status != "passed" for status in result["record"]["tests"].values()))
        cap = 2097152
        dataset = decode(args.dataset.read_bytes(), cap)
        review = decode(args.review.read_bytes(), cap) if args.review else None
        result = prepare_requests(dataset, args.run_id) if args.requests else evaluate(dataset, review)
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError, ValidationError, AttributeError):
        print("E_EVALUATION: Invalid dataset or independent review input.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
