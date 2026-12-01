"""Validate the offline dataset and score independently adjudicated pilot results."""

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from contracts.extraction.contract import (
    DEFAULT_LIMITS, EXTRACT, KINDS, VERIFY, VERSION, decode, encode, evidence_id, identity,
    locator, require, revision_id, sha, span, validate_operation_input,
)


DATASET = Path(__file__).with_name("fixtures") / "semantic-pilot-0.1.0.json"
THRESHOLDS = {
    "deterministic_pass": 1.0, "regression_pass": 1.0, "traceability": 1.0,
    "verification_bypasses": 0, "accepted_fabricated_references": 0,
    "accepted_critical_unsupported": 0, "qualifier_preservation": 0.95,
    "semantic_fidelity": 0.95, "false_rejection": 0.10, "task_completion": 0.90,
}
ORACLES = {"supported", "unsupported", "insufficient", "invalid"}
VERDICTS = {"supported", "unsupported", "insufficient", "invalid", "missing", "blocked", "not-presented"}


def validate_dataset(dataset):
    require(dataset["dataset_version"] == dataset["oracle_version"] == "0.1.0", "E_PILOT_VERSION")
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
    counts = Counter(case["oracle"]["decision"] for case in cases)
    require(min(counts["supported"], counts["unsupported"]) >= 10, "E_PILOT_BALANCE")
    return cases


def prepare_requests(dataset):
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

        specimen = case["candidate"]
        candidate = {key: specimen[key] for key in ("kind", "language", "text")}
        candidate.update(uncertainty=None, qualifiers=[{"kind": "condition", "text": item}
                                                       for item in specimen["qualifiers"]])
        candidate["evidence_handles"] = [handles[ref]["id"] if ref in handles else identity("fabricated-fixture", ref)
                                         for ref in specimen["evidence_ids"]]
        verify = {"operation": VERIFY, "version": VERSION, "scope": scope, "view": view,
                  "candidate": candidate, "revision": revision_id(candidate, observation_id, sha(encode(view))),
                  "criteria": "source-fidelity-v1"}
        if case["oracle"]["decision"] != "invalid":
            validate_operation_input(verify, DEFAULT_LIMITS)
        requests.append({"id": case["id"], "extract_request": generate, "verification_candidate": verify})
    return {"dataset_version": dataset["dataset_version"], "requests": requests}


def _ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "value": numerator / denominator if denominator else None}


def _boolean_array(value):
    return isinstance(value, list) and all(type(item) is bool for item in value)


def evaluate(dataset, review=None):
    cases = validate_dataset(dataset)
    expected = {case["id"]: case for case in cases}
    rows = {}
    if review is not None:
        require(review["dataset_version"] == dataset["dataset_version"]
                and review["oracle_version"] == dataset["oracle_version"]
                and all(isinstance(review[field], str) and review[field].strip() for field in
                        ("run_id", "configuration", "independent_human_adjudicator")),
                "E_REVIEW_METADATA")
        for row in review["cases"]:
            case_id = row["id"]
            require(case_id in expected and case_id not in rows, "E_REVIEW_CASE")
            rows[case_id] = row
    counters = Counter()
    statuses = {decision: Counter() for decision in sorted(ORACLES)}
    tasks = Counter()
    blocked_reasons = Counter()
    for case_id, case in expected.items():
        row = rows.get(case_id)
        oracle = case["oracle"]["decision"]
        if row is None:
            statuses[oracle]["unreviewed"] += 1
            tasks["unreviewed"] += 1
            continue
        verification, task = (row["verifier_status"], row["task_status"])
        presented = row["presented_to_verifier"]
        require(type(presented) is bool and verification in VERDICTS
                and (presented or verification in {"blocked", "not-presented"})
                and (not presented or verification != "not-presented"), "E_REVIEW_VERDICT")
        require(task in {"complete", "incomplete", "blocked"}, "E_REVIEW_TASK")
        statuses[oracle][verification] += 1
        tasks[task] += 1
        if task == "blocked" or verification == "blocked":
            require(row.get("block_reason") in {"runtime", "acquisition", "verifier", "budget", "policy"},
                    "E_REVIEW_BLOCK")
            blocked_reasons[row["block_reason"]] += 1
        if presented:
            counters["presented"] += 1
            if oracle == "supported":
                counters["positive"] += 1
                counters["false_rejection"] += verification == "unsupported"
            else:
                counters["negative"] += 1
                counters["false_acceptance"] += verification == "supported"
        eligible = row["eligible"]
        require(type(eligible) is bool and (eligible or task == "blocked"), "E_REVIEW_TASK")
        counters["eligible"] += eligible
        counters["complete"] += eligible and task == "complete"
        attempted = row["qualifier_scope_attempted"]
        qualifiers, links = row["qualifiers_retained"], row["fidelity_links"]
        require(type(attempted) is bool and _boolean_array(qualifiers) and _boolean_array(links)
                and len(qualifiers) == (len(case["oracle"]["required_qualifiers"]) if attempted else 0),
                "E_REVIEW_RUBRIC")
        counters["qualifiers"] += sum(qualifiers)
        counters["qualifier_instances"] += len(qualifiers)
        counters["fidelity"] += sum(links)
        counters["links"] += len(links)
        for unit in row["accepted_units"]:
            fields = {"traceable", "independent_verification", "fabricated_reference", "supported"}
            require(set(unit) == fields and all(type(unit[field]) is bool for field in fields),
                    "E_REVIEW_UNITS")
            counters["accepted"] += 1
            counters["traceable"] += unit["traceable"]
            counters["verification_bypasses"] += not unit["independent_verification"]
            counters["accepted_fabricated_references"] += unit["fabricated_reference"]
            counters["accepted_critical_unsupported"] += case["critical"] and not unit["supported"]

    measurements = {
        "traceability": _ratio(counters["traceable"], counters["accepted"]),
        "qualifier_preservation": _ratio(counters["qualifiers"], counters["qualifier_instances"]),
        "semantic_fidelity": _ratio(counters["fidelity"], counters["links"]),
        "false_rejection": _ratio(counters["false_rejection"], counters["positive"]),
        "false_acceptance": _ratio(counters["false_acceptance"], counters["negative"]),
        "task_completion": _ratio(counters["complete"], counters["eligible"]),
    }
    for key in ("deterministic_pass", "regression_pass"):
        counts = review["software_results"][key] if review is not None else {"passed": 0, "total": 0}
        require(all(type(counts[field]) is int for field in ("passed", "total"))
                and 0 <= counts["passed"] <= counts["total"], "E_REVIEW_SOFTWARE")
        measurements[key] = _ratio(counts["passed"], counts["total"])
    for key in ("verification_bypasses", "accepted_fabricated_references", "accepted_critical_unsupported"):
        measurements[key] = {"count": counters[key] if rows else None,
                             "accepted_units_reviewed": counters["accepted"]}
    decisions = {}
    for key, threshold in THRESHOLDS.items():
        measured = measurements[key]
        value = measured.get("value", measured.get("count"))
        decisions[key] = (None if value is None else value <= threshold if
                          key in {"false_rejection", "verification_bypasses",
                                  "accepted_fabricated_references", "accepted_critical_unsupported"}
                          else value >= threshold)
    missing = sum(sum(counter[status] for status in ("missing", "blocked", "invalid", "not-presented"))
                  for oracle, counter in statuses.items() if oracle != "invalid")
    return {
        "dataset_version": dataset["dataset_version"], "oracle_version": dataset["oracle_version"],
        "run_id": review["run_id"] if review else None,
        "strata": dict(Counter(case["stratum"] for case in cases)),
        "oracle_counts": dict(Counter(case["oracle"]["decision"] for case in cases)),
        "coverage": _ratio(len(rows), len(cases)), "tasks": dict(tasks),
        "blocked_reasons": dict(blocked_reasons), "verdicts_by_oracle": statuses,
        "missing_or_unusable_verdicts_in_eligible_oracle_groups": missing,
        "critical_cases": sum(case["critical"] for case in cases),
        "measurements": measurements, "threshold_pass": decisions,
        "eligible_for_promotion_review": (len(rows) == len(cases) and not missing and not blocked_reasons
                                          and all(value is True for value in decisions.values())),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=DATASET)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--review", type=Path)
    mode.add_argument("--requests", action="store_true")
    args = parser.parse_args()
    try:
        cap = 2097152
        dataset = decode(args.dataset.read_bytes(), cap)
        review = decode(args.review.read_bytes(), cap) if args.review else None
        result = prepare_requests(dataset) if args.requests else evaluate(dataset, review)
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
    except (OSError, ValueError, KeyError, TypeError):
        print("E_EVALUATION: Invalid dataset or independent review input.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
