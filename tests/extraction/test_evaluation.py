"""EX-15 validates review fixtures and scoring arithmetic without calling a model."""

import json
import unittest

from evaluate import DATASET, evaluate, prepare_requests, validate_dataset
from contracts.extraction.contract import DEFAULT_LIMITS, Rejected, validate_operation_input


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        self.dataset = json.loads(DATASET.read_bytes())

    def test_ex15_dataset_oracles_and_pending_empirical_state(self):
        cases = validate_dataset(self.dataset)
        self.assertEqual(len(cases), 36)
        report = evaluate(self.dataset)
        self.assertEqual(report["coverage"], {"numerator": 0, "denominator": 36, "value": 0})
        self.assertIsNone(report["measurements"]["false_rejection"]["value"])
        self.assertFalse(report["eligible_for_promotion_review"])

    def test_ex15_scoring_reports_false_rejection_bypasses_and_missing_separately(self):
        cases = validate_dataset(self.dataset)
        template = {"presented_to_verifier": True, "eligible": True, "qualifier_scope_attempted": False,
                    "qualifiers_retained": [], "fidelity_links": [True, False], "accepted_units": [],
                    "task_status": "incomplete"}
        review = {"dataset_version": "0.1.0", "oracle_version": "0.1.0",
                  "run_id": "arithmetic-double", "configuration": "synthetic",
                  "independent_human_adjudicator": "synthetic-oracle",
                  "software_results": {"deterministic_pass": {"passed": 1, "total": 1},
                                       "regression_pass": {"passed": 47, "total": 47}},
                  "cases": [
                      {**template, "id": next(c["id"] for c in cases if c["oracle"]["decision"] == "supported"),
                       "verifier_status": "unsupported"},
                      {**template, "id": next(c["id"] for c in cases if c["oracle"]["decision"] == "unsupported"),
                       "verifier_status": "supported", "accepted_units": [
                           {"traceable": False, "independent_verification": False,
                            "fabricated_reference": True, "supported": False}]},
                      {**template, "id": next(c["id"] for c in cases if c["oracle"]["decision"] == "insufficient"),
                       "verifier_status": "missing"},
                  ]}
        report = evaluate(self.dataset, review)
        measured = report["measurements"]
        self.assertEqual(measured["false_rejection"]["value"], 1)
        self.assertEqual(measured["false_acceptance"]["denominator"], 2)
        self.assertEqual(measured["verification_bypasses"]["count"], 1)
        self.assertEqual(measured["accepted_critical_unsupported"]["count"], 1)
        self.assertEqual(report["missing_or_unusable_verdicts_in_eligible_oracle_groups"], 1)
        self.assertEqual(report["tasks"]["unreviewed"], 33)
        self.assertFalse(report["eligible_for_promotion_review"])

    def test_ex15_prepared_requests_keep_oracles_outside_model_context(self):
        records = prepare_requests(self.dataset)["requests"]
        self.assertEqual(len(records), 36)
        by_id = {record["id"]: record for record in records}
        for case in self.dataset["cases"]:
            record = by_id[case["id"]]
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
