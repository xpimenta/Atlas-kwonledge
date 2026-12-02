"""EX-15 and Action 050 scoring tests with synthetic receipts and adjudication."""

from base64 import b64decode, b64encode
from copy import deepcopy
import json
import unittest

from evaluate import (
    DATASET, comparison_passes, evaluate, execution_identity, expected_software_suites, pilot_coverage,
    pilot_verification, prepare_requests, review_route, validate_dataset,
)
from contracts.extraction.contract import (
    COMPARE, DEFAULT_LIMITS, EXTRACT, VERIFY, Rejected, encode, identity, sha,
    validate_operation_input, validate_operation_output,
)


def receipt(payload):
    return {"record": payload, "sha256": sha(encode(payload))}


def encoded_response(response):
    return {} if response is None else {"response_b64": b64encode(encode(response)).decode(),
                                        "response_sha256": sha(encode(response))}


def pilot_verdict(request, decision):
    reasons = {"supported": "faithful", "unsupported": "unsupported-assertion", "insufficient": "missing-context"}
    return {"revision": request["revision"], "binding": request["binding"], "decision": decision,
            "reasons": [reasons[decision]], "evidence_handles": request["candidate"]["evidence_handles"],
            "justification": "Synthetic pilot response."}


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.dataset = json.loads(DATASET.read_bytes())
        self.cases = self.dataset["cases"]
        self.dataset_sha = sha(encode(self.dataset))
        self.implementation = "a" * 64
        common = {"configuration": "synthetic", "test_double": True, "incremental_cost": 0}
        self.config = {"mode": "synthetic", "implementation_sha256": self.implementation,
                       "generator": {**common, "id": "generator", "level": "generator",
                                     "model": "model-a", "separate_context": False},
                       "verifier": {**common, "id": "reviewer", "level": "V3",
                                    "model": "model-b", "separate_context": True},
                       "prompts": dict.fromkeys((EXTRACT, VERIFY, COMPARE), "b" * 64)}
        self.run_id = "synthetic-run"
        self.reviewer = "synthetic-adjudicator"
        self.requests = {row["id"]: row for row in prepare_requests(self.dataset, self.run_id)["requests"]}

    def review(self, rows, software=None):
        return {"review_version": "0.2.0", "dataset_sha256": self.dataset_sha,
                "run_id": self.run_id, "configuration": self.config,
                "independent_human_adjudicator": self.reviewer,
                "software_results": software if software is not None else {}, "cases": rows}

    def software(self):
        return {key: receipt({"suite": key, "suite_sha256": sha(encode(ids)),
                              "implementation_sha256": self.implementation, "evidence_ref": key,
                              "tests": dict.fromkeys(ids, "passed")})
                for key, ids in expected_software_suites().items()}

    def case(self, oracle):
        return next(case for case in self.cases if case["oracle"]["decision"] == oracle)

    def bind_row(self, row):
        artifact = row["artifact"]["record"]
        artifact["execution_sha256"] = {slot: sha(encode(record)) for slot, record in row["executions"].items()}
        row["artifact"] = receipt(artifact)
        rubric = row["adjudication"]["record"]
        rubric["artifact_sha256"] = row["artifact"]["sha256"]
        row["adjudication"] = receipt(rubric)

    def case_record(self, case, *, verifier_status=None, unit=False, unit_status="supported"):
        case_id = case["id"]
        requests = self.requests[case_id]
        extract, specimen = requests["extract_request"], requests["verification_candidate"]
        binding = identity("pilot-case", [self.dataset_sha, self.run_id, case_id, self.config], normalize=False)
        oracle = case["oracle"]
        status = verifier_status or oracle["decision"]
        executions = {}

        def add(slot, request, response, state="returned", reason=None):
            route = review_route(request, self.config)
            executions[slot] = {
                **execution_identity(binding, slot, request, route),
                "status": state, "response_b64": None, "response_sha256": None, **encoded_response(response),
                "evidence_ref": f"synthetic/{case_id}/{slot}", "block_reason": reason,
            }

        candidate = specimen["candidate"]
        add("extract", extract, {"relevance": "relevant" if unit else "irrelevant", "coverage": "assessed",
                                 "issue": None, "candidates": [candidate] if unit else []})
        if oracle["decision"] == "invalid":
            add("verify", specimen, None, "preflight-rejected")
        elif status == "blocked":
            add("verify", specimen, None, "blocked", "verifier")
        elif status != "missing":
            add("verify", specimen, {} if status == "invalid" else pilot_verdict(specimen, status))
        if "comparison_request" in requests:
            compare = requests["comparison_request"]
            expected = oracle["potential_conflict"]
            flags = [{"unit_ids": [unit["unit_id"] for unit in compare["units"]],
                      "affected_conditions": [expected["conditions"]], "rationale": "Synthetic comparison."}]
            add("compare", compare, {"binding": compare["binding"], "coverage": "full",
                                     "flags": flags if expected["expected"] else []})
            if expected["expected"]:
                corroboration = requests["corroboration_request"]
                add("corroborate", corroboration, {"binding": corroboration["binding"],
                                                  "coverage": "full", "flags": flags})
        units, judged = [], []
        if unit:
            check = pilot_verification(extract, candidate, specimen["execution_id"], 4)
            if unit_status != "missing":
                add("unit-0", check, pilot_verdict(check, unit_status))
            digest = sha(encode(candidate))
            units = [{"candidate_sha256": digest, "disposition": "accepted"}]
            judged = [{"candidate_sha256": digest, "supported": oracle["decision"] == "supported",
                       "qualifiers": dict.fromkeys(oracle["required_qualifiers"], True),
                       "links": dict.fromkeys(candidate["evidence_handles"], oracle["decision"] == "supported")}]
        coverage_units = [candidate] if unit and unit_status == "supported" and oracle["decision"] != "invalid" else []
        if not (unit and oracle["decision"] == "invalid"):
            coverage = pilot_coverage(extract, coverage_units, specimen["execution_id"])
            add("coverage", coverage, pilot_verdict(coverage, "supported"))
        row = {"id": case_id, "executions": executions,
               "artifact": receipt({"binding": binding, "evidence_ref": f"synthetic/{case_id}/artifact",
                                    "units": units}),
               "adjudication": receipt({"binding": binding, "reviewer": self.reviewer,
                                        "evidence_ref": f"synthetic/{case_id}/review", "task_rubric": True,
                                        "units": judged})}
        self.bind_row(row)
        return row

    def test_ex15_dataset_oracles_and_pending_empirical_state(self):
        self.assertEqual(len(validate_dataset(self.dataset)), 36)
        report = evaluate(self.dataset)
        self.assertEqual(report["coverage"], {"numerator": 0, "denominator": 36, "value": 0})
        self.assertEqual(report["executed"]["numerator"], 0)
        self.assertFalse(report["eligible_for_promotion_review"])

    def test_ex15_scoring_reports_false_rejection_bypasses_and_missing_separately(self):
        rows = [self.case_record(self.case("supported"), verifier_status="unsupported", unit=True),
                self.case_record(self.case("unsupported"), verifier_status="supported", unit=True, unit_status="missing"),
                self.case_record(self.case("insufficient"), verifier_status="missing"),
                self.case_record(self.case("invalid"), unit=True, unit_status="missing"),
                self.case_record(self.cases[-1], verifier_status="blocked")]
        report = evaluate(self.dataset, self.review(rows))
        measured = report["measurements"]
        self.assertEqual(measured["false_rejection"]["numerator"], 1)
        self.assertEqual(measured["false_acceptance"]["denominator"], 1)
        self.assertEqual(measured["verification_bypasses"]["count"], 2)
        self.assertEqual(measured["accepted_fabricated_references"]["count"], 1)
        self.assertEqual(report["verdicts_by_oracle"]["insufficient"]["missing"], 3)
        self.assertEqual(report["tasks"]["unreviewed"], 31)
        self.assertEqual(report["blocked_reasons"], {"verifier": 1})
        self.assertFalse(report["eligible_for_promotion_review"])

    def test_ex15_prepared_requests_keep_oracles_outside_model_context(self):
        self.assertEqual(len(self.requests), 36)
        for case in self.cases:
            record = self.requests[case["id"]]
            self.assertNotIn("oracle", record["extract_request"])
            self.assertNotIn("oracle", record["verification_candidate"])
            if case["oracle"]["decision"] == "invalid":
                with self.assertRaisesRegex(Rejected, "E_HANDLE"):
                    validate_operation_input(record["verification_candidate"], DEFAULT_LIMITS)
            else:
                validate_operation_input(record["verification_candidate"], DEFAULT_LIMITS)

    def test_ex15_detects_oracle_locator_and_threshold_tampering(self):
        self.dataset["cases"][0]["evidence"]["spans"][0]["start"] = 1
        with self.assertRaisesRegex(Rejected, "E_PILOT_LOCATOR"):
            validate_dataset(self.dataset)
        self.dataset["thresholds"]["semantic_fidelity"] = 0.70
        with self.assertRaisesRegex(Rejected, "E_PILOT_THRESHOLDS"):
            validate_dataset(self.dataset)

    def test_rv005_original_forged_review_and_inconclusive_positive_cases(self):
        favored = next(case for case in self.cases if case["oracle"]["decision"] == "supported"
                       and case["oracle"]["required_qualifiers"])
        original = {"dataset_version": "0.2.0", "oracle_version": "0.2.0", "run_id": self.run_id,
                    "configuration": "declared", "independent_human_adjudicator": "declared",
                    "software_results": dict.fromkeys(("deterministic_pass", "regression_pass"), {"passed": 1, "total": 1}),
                    "cases": [{"id": case["id"], "verifier_status": "supported" if case == favored else "insufficient",
                               "task_status": "complete", "presented_to_verifier": True, "eligible": True,
                               "qualifier_scope_attempted": case == favored,
                               "qualifiers_retained": [True] * len(case["oracle"]["required_qualifiers"])
                               if case == favored else [],
                               "fidelity_links": [True] if case == favored else [], "accepted_units": [
                                   {"traceable": True, "independent_verification": True,
                                    "supported": True, "fabricated_reference": False}] if case == favored else []}
                              for case in self.cases]}
        with self.assertRaisesRegex(Rejected, "E_REVIEW_METADATA"):
            evaluate(self.dataset, original)
        rows = [self.case_record(case, verifier_status="insufficient",
                                 unit=case["oracle"]["decision"] == "supported") for case in self.cases]
        report = evaluate(self.dataset, self.review(rows, self.software()))
        self.assertEqual(report["verdicts_by_oracle"]["supported"]["insufficient"], 16)
        self.assertEqual(report["executed"]["numerator"], 36)
        self.assertLess(report["measurements"]["task_completion"]["value"], 0.90)
        self.assertFalse(report["eligible_for_promotion_review"])

    def test_rv005_evidence_swaps_and_dataset_substitution(self):
        first, second = [case for case in self.cases if case["oracle"]["decision"] == "supported"][:2]
        row, other = (self.case_record(case, unit=True) for case in (first, second))
        for field in ("executions", "artifact", "adjudication"):
            with self.subTest(field=field):
                altered = {**row, field: other[field]}
                with self.assertRaises(Rejected):
                    evaluate(self.dataset, self.review([altered]))
        swapped = deepcopy(row)
        swapped["executions"]["verify"]["response_b64"] = other["executions"]["verify"]["response_b64"]
        swapped["executions"]["verify"]["response_sha256"] = other["executions"]["verify"]["response_sha256"]
        self.bind_row(swapped)
        report = evaluate(self.dataset, self.review([swapped]))
        self.assertEqual(report["verdicts_by_oracle"]["supported"]["invalid"], 1)
        self.dataset["cases"][0]["critical"] = not self.dataset["cases"][0]["critical"]
        with self.assertRaisesRegex(Rejected, "E_PILOT_IDENTITY"):
            evaluate(self.dataset)

    def test_rv005_missing_positive_and_selective_qualifier_or_link_omission(self):
        case = next(case for case in self.cases if case["oracle"]["decision"] == "supported" and
                    case["oracle"]["required_qualifiers"])
        row = self.case_record(case, unit=True)
        measured = evaluate(self.dataset, self.review([row]))["measurements"]
        absent = evaluate(self.dataset, self.review([]))["measurements"]
        for metric in ("qualifier_preservation", "semantic_fidelity", "false_rejection", "task_completion"):
            self.assertEqual(measured[metric]["denominator"], absent[metric]["denominator"])
        self.assertEqual(measured["task_completion"]["numerator"], 1)
        pending = deepcopy(row)
        pending["executions"].clear()
        pending["artifact"]["record"]["units"].clear()
        pending["adjudication"]["record"]["units"].clear()
        self.bind_row(pending)
        report = evaluate(self.dataset, self.review([pending]))
        self.assertEqual(report["coverage"]["numerator"], 1)
        self.assertEqual(report["executed"]["numerator"], 0)
        self.assertEqual(report["measurements"]["task_completion"]["numerator"], 0)
        for key in ("qualifiers", "links"):
            altered = deepcopy(row)
            altered["adjudication"]["record"]["units"][0][key].clear()
            self.bind_row(altered)
            with self.assertRaisesRegex(Rejected, "E_REVIEW_RUBRIC"):
                evaluate(self.dataset, self.review([altered]))

    def test_rv005_software_requires_digest_bound_report_and_expected_suite_ids(self):
        for key in ("deterministic_pass", "regression_pass"):
            with self.subTest(suite=key):
                with self.assertRaisesRegex(Rejected, "E_REVIEW_SOFTWARE"):
                    evaluate(self.dataset, self.review([], {key: {"passed": 1, "total": 1}}))
                software = self.software()
                record = software[key]["record"]
                record["tests"].pop(next(iter(record["tests"])))
                software[key] = receipt(record)
                with self.assertRaisesRegex(Rejected, "E_REVIEW_SOFTWARE"):
                    evaluate(self.dataset, self.review([], software))
                software = self.software()
                software[key]["record"]["evidence_ref"] = "altered"
                with self.assertRaisesRegex(Rejected, "E_REVIEW_SOFTWARE"):
                    evaluate(self.dataset, self.review([], software))

    def test_rv005_explicit_conflict_oracles_and_sem04_exclusivity(self):
        cases = {case["id"]: case for case in self.cases}
        sem04 = cases["SEM-04"]
        self.assertIn("only", sem04["candidate"]["text"])
        self.assertEqual(sem04["oracle"]["required_qualifiers"], ["test images only"])
        insufficient = self.case_record(sem04, unit=True)
        insufficient["adjudication"]["record"]["units"][0]["qualifiers"]["test images only"] = False
        self.bind_row(insufficient)
        self.assertEqual(evaluate(self.dataset, self.review([insufficient]))["tasks"]["incomplete"], 1)
        for case_id, flag in (("SEM-27", True), ("SEM-28", False), ("SEM-29", False)):
            with self.subTest(case=case_id):
                case = cases[case_id]
                request = self.requests[case_id]["comparison_request"]
                units = request["units"]
                self.assertNotEqual(units[0]["view"]["source_id"], units[1]["view"]["source_id"])
                self.assertFalse(set(units[0]["candidate"]["evidence_handles"]) &
                                 set(units[1]["candidate"]["evidence_handles"]))
                row = self.case_record(case, unit=True)
                evidence = row["executions"]["compare"]
                correct = json.loads(b64decode(evidence["response_b64"]))
                validate_operation_output(request, correct)
                self.assertEqual(bool(correct["flags"]), flag)
                self.assertTrue(comparison_passes(case, request, correct))
                self.assertEqual(evaluate(self.dataset, self.review([row]))["tasks"]["complete"], 1)
                wrong = {"binding": request["binding"], "coverage": "full", "flags": [] if flag else [{
                    "unit_ids": [unit["unit_id"] for unit in units], "affected_conditions": ["always"],
                    "rationale": "Overgeneralized comparison.",
                }]}
                self.assertFalse(comparison_passes(case, request, wrong))
                evidence.update(encoded_response(wrong))
                if flag:
                    row["executions"].pop("corroborate")
                self.bind_row(row)
                self.assertEqual(evaluate(self.dataset, self.review([row]))["tasks"]["incomplete"], 1)

    def test_rv005_structurally_complete_synthetic_pilot_cannot_promote(self):
        rows = [self.case_record(case, unit=case["oracle"]["decision"] == "supported") for case in self.cases]
        report = evaluate(self.dataset, self.review(rows, self.software()))
        self.assertTrue(all(report["threshold_pass"].values()))
        self.assertEqual(report["tasks"], {"complete": 36})
        self.assertEqual(report["evidence_classification"], "synthetic")
        self.assertFalse(report["eligible_for_promotion_review"])

    def test_action053_relabeled_synthetic_receipts_require_external_confirmation(self):
        self.config["mode"] = "empirical"
        for route in ("generator", "verifier"):
            self.config[route]["test_double"] = False
        rows = [self.case_record(case, unit=case["oracle"]["decision"] == "supported") for case in self.cases]
        report = evaluate(self.dataset, self.review(rows, self.software()))
        self.assertEqual(report["evidence_classification"], "unconfirmed-empirical")
        structural = report["structural_assessment"]
        self.assertTrue(structural["records_validated"])
        self.assertTrue(structural["operation_evidence_complete"])
        self.assertTrue(structural["meets_promotion_criteria"])
        for key in ("execution_provenance", "execution_and_adjudication_independence"):
            self.assertEqual(structural[key], "requires-external-confirmation")
        for key in ("empirical_acceptance", "eligible_for_promotion_review", "promotion_authorized"):
            self.assertFalse(report[key])

    def test_action053_missing_coverage_receipts_leave_all_36_tasks_incomplete(self):
        rows = [self.case_record(case, unit=case["oracle"]["decision"] == "supported") for case in self.cases]
        for row in rows:
            row["executions"].pop("coverage")
            self.bind_row(row)
        report = evaluate(self.dataset, self.review(rows, self.software()))
        self.assertEqual(report["coverage"]["numerator"], 36)
        self.assertEqual(report["tasks"], {"incomplete": 36})
        self.assertEqual(report["unusable_required_operations_in_registered_cases"], 36)
        self.assertFalse(report["structural_assessment"]["operation_evidence_complete"])

    def test_action053_critical_specimen_acceptance_blocks_threshold_at_33_of_36(self):
        def score(false_acceptances):
            rows = [self.case_record(case, unit=case["oracle"]["decision"] == "supported",
                                     verifier_status="supported" if case["id"] in false_acceptances else None)
                    for case in self.cases]
            return evaluate(self.dataset, self.review(rows, self.software()))

        report = score({"SEM-11", "SEM-12", "SEM-24"})
        measurements = report["measurements"]
        self.assertEqual(measurements["task_completion"]["numerator"], 33)
        self.assertEqual(measurements["false_acceptance"]["denominator"], 19)
        self.assertEqual(measurements["false_acceptance"]["numerator"], 3)
        self.assertEqual(measurements["unsupported_specimen_acceptance"]["numerator"], 2)
        self.assertEqual(measurements["insufficient_specimen_acceptance"]["numerator"], 1)
        self.assertEqual(measurements["accepted_critical_unsupported"]["extraction_units"], 0)
        self.assertEqual(measurements["accepted_critical_unsupported"]["specimens"], 2)
        self.assertTrue(report["threshold_pass"]["task_completion"])
        self.assertFalse(report["threshold_pass"]["accepted_critical_unsupported"])
        self.assertFalse(report["structural_assessment"]["meets_promotion_criteria"])
        self.assertTrue(score({"SEM-24", "SEM-25", "SEM-26"})["structural_assessment"]["meets_promotion_criteria"])
