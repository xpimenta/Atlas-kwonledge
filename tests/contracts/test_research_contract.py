import copy
import json
import unittest
from pathlib import Path

from jsonschema import ValidationError

from contracts.research.validation import (
    normalize_url,
    source_id,
    validate_assignment,
    validate_catalog,
)

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class ResearchContractTests(unittest.TestCase):
    def setUp(self):
        self.assignment = fixture("assignment.json")
        self.catalog = fixture("catalog-v1.1.0.json")
        self.source = self.catalog["sources"][0]

    def test_valid_assignment(self):
        validate_assignment(self.assignment)

    def test_valid_catalog_with_explicit_and_default_prefs(self):
        self.assertNotIn("source_policy", self.catalog["assignment"])
        self.assertIn("research_constraints", self.catalog["assignment"])
        validate_catalog(self.catalog, self.assignment)

    def test_missing_assignment_context(self):
        for field in ("assignment_id", "learning_objective"):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                assignment = dict(self.assignment)
                del assignment[field]
                validate_assignment(assignment)
        for field in ("assignment", "effective_preferences"):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                catalog = dict(self.catalog)
                del catalog[field]
                validate_catalog(catalog)
        del self.catalog["assignment"]["learning_objective"]
        with self.assertRaises(ValidationError):
            validate_catalog(self.catalog)

    def test_assignment_snapshot_and_defaults_must_match(self):
        self.catalog["assignment"]["source_policy"] = "official-first"
        with self.assertRaisesRegex(ValidationError, "differs from the original"):
            validate_catalog(self.catalog, self.assignment)
        self.catalog["effective_preferences"]["languages"] = []
        with self.assertRaisesRegex(ValidationError, "Effective preferences"):
            validate_catalog(self.catalog)

    def test_conflicting_policy_invalid(self):
        self.assignment["source_policy"] = "complementary-first"
        with self.assertRaises(ValidationError):
            validate_assignment(self.assignment)

    def test_invalid_calendar_dates(self):
        for field in ("published_at", "last_updated_at", "content_effective_at"):
            with self.subTest(field=field):
                catalog = copy.deepcopy(self.catalog)
                catalog["sources"][0][field] = "2026-02-30"
                with self.assertRaises(ValidationError) as failure:
                    validate_catalog(catalog)
                self.assertTrue(
                    any(error.validator == "format" for error in failure.exception.context)
                )

    def test_invalid_timestamps(self):
        self.catalog["started_at"] = "2026-04-31T10:00:00Z"
        with self.assertRaisesRegex(ValidationError, "'date-time'"):
            validate_catalog(self.catalog)
        self.catalog["started_at"] = "2026-04-01T10:00:00"
        with self.assertRaises(ValidationError):
            validate_catalog(self.catalog)

    def test_timestamp_order_uses_instants(self):
        self.catalog["started_at"] = "2026-04-01T11:00:00+01:00"
        validate_catalog(self.catalog)
        self.source["retrieved_at"] = "2026-04-01T10:11:00Z"
        with self.assertRaisesRegex(ValidationError, "outside the execution interval"):
            validate_catalog(self.catalog)
        self.catalog["completed_at"] = "2026-04-01T09:59:00Z"
        with self.assertRaisesRegex(ValidationError, "precedes start"):
            validate_catalog(self.catalog)

    def test_invalid_validation_status(self):
        self.source["validation_status"] = "validated"
        with self.assertRaises(ValidationError):
            validate_catalog(self.catalog)

    def test_invalid_source_identity(self):
        self.source["source_id"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValidationError, "differs from the verified URL hash"):
            validate_catalog(self.catalog)
        self.source["verified_url"] = "https://user@example.test/rain"
        with self.assertRaisesRegex(ValidationError, "no userinfo"):
            validate_catalog(self.catalog)

    def test_duplicate_source_identifiers(self):
        duplicate = dict(self.source, relevance="Alternative discovery observation.")
        self.catalog["sources"].append(duplicate)
        with self.assertRaisesRegex(ValidationError, "Duplicate source identifier"):
            validate_catalog(self.catalog)

    def independent_execution(self):
        second = fixture("catalog-v1.1.0.json")
        execution_id = "22222222-2222-4222-8222-222222222222"
        second["artifact_path"] = second["artifact_path"].replace(
            second["execution_id"], execution_id
        )
        second["execution_id"] = execution_id
        return second

    def test_stable_identity_across_independent_executions(self):
        second = self.independent_execution()
        observed = second["sources"][0]
        observed["verified_url"] = "HTTPS://EXAMPLE.TEST:443/guides/rain?edition=2&locale=en"
        observed["source_id"] = source_id(observed["verified_url"])
        observed["retrieved_at"] = "2026-04-01T10:05:00Z"
        validate_catalog(self.catalog)
        validate_catalog(second)
        self.assertEqual(self.source["source_id"], observed["source_id"])
        self.assertNotEqual(self.catalog["artifact_path"], second["artifact_path"])

    def test_url_normalization_preserves_resource_selectors(self):
        self.assertEqual(normalize_url("HTTP://Example.test:80"), "http://example.test/")
        for first, second in (
            ("?edition=1", "?edition=2"),
            ("?a=1&b=2", "?b=2&a=1"),
            ("?a=1&a=2", "?a=2&a=1"),
            ("", "?"),
            ("#guide-1", "#guide-2"),
            ("/Guide", "/guide"),
            ("/%2F", "//"),
            ("/a", "/a/"),
        ):
            with self.subTest(first=first, second=second):
                self.assertNotEqual(
                    source_id("https://example.test" + first),
                    source_id("https://example.test" + second),
                )

    def test_distinct_versions_of_same_source(self):
        second = self.independent_execution()
        observed = second["sources"][0]
        observed["content_version"]["value"] = "2.1"
        validate_catalog(self.catalog)
        validate_catalog(second)
        self.assertEqual(self.source["source_id"], observed["source_id"])
        self.assertNotEqual(self.source["content_version"], observed["content_version"])
        observed["content_version"] = None
        validate_catalog(second)

    def test_unsafe_or_mismatched_paths(self):
        path = self.catalog["artifact_path"]
        for unsafe in (
            "/" + path,
            path.replace("/research/", "/../"),
            path.replace("/", "\\"),
            path.replace("RES-SYNTHETIC-001", "%2e%2e"),
            path.replace("RES-SYNTHETIC-001", "OTHER"),
            path + "\n",
        ):
            with self.subTest(path=unsafe), self.assertRaises(ValidationError):
                self.catalog["artifact_path"] = unsafe
                validate_catalog(self.catalog)

    def test_legacy_read_compatibility_without_enrichment(self):
        legacy = fixture("catalog-v1.0.0.json")
        original = copy.deepcopy(legacy)
        validate_catalog(legacy)
        self.assertEqual(legacy, original)
        self.assertNotIn("assignment", legacy)
        with self.assertRaisesRegex(ValidationError, "cannot verify an assignment snapshot"):
            validate_catalog(legacy, self.assignment)
        legacy["schema_version"] = "1.1.0"
        with self.assertRaises(ValidationError):
            validate_catalog(legacy)

    def test_unknown_version_rejected(self):
        self.catalog["schema_version"] = "2.0.0"
        with self.assertRaisesRegex(ValidationError, "Unsupported or missing"):
            validate_catalog(self.catalog)


if __name__ == "__main__":
    unittest.main()
