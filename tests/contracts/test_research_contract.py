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
        for policy in ("complementary-first", ["official-first", "complementary-first"]):
            with self.subTest(policy=policy):
                self.assignment["source_policy"] = policy
                with self.assertRaisesRegex(ValidationError, "'official-first' was expected"):
                    validate_assignment(self.assignment)
                for field in ("assignment", "effective_preferences"):
                    with self.subTest(field=field):
                        catalog = copy.deepcopy(self.catalog)
                        catalog[field]["source_policy"] = policy
                        with self.assertRaisesRegex(ValidationError, "'official-first' was expected"):
                            validate_catalog(catalog)

    def test_access_status_requires_matching_retrieval_timestamp(self):
        retrieved = self.source["retrieved_at"]
        self.catalog.update(attempt_observability="unavailable", attempts=[])
        for status in ("accessible", "blocked", "unavailable", "unverified",
                       "sign-in-required", "paywalled"):
            for timestamp in (retrieved, None):
                with self.subTest(status=status, timestamp=timestamp):
                    self.source.update(access_status=status, retrieved_at=timestamp)
                    if (status == "accessible") == (timestamp is not None):
                        validate_catalog(self.catalog)
                    else:
                        with self.assertRaises(ValidationError) as failure:
                            validate_catalog(self.catalog)
                        self.assertEqual(list(failure.exception.path), ["sources", 0, "retrieved_at"])

    def test_attempt_observability(self):
        attempts = self.catalog["attempts"]
        for status, history, valid in (
            ("complete", [], True),
            ("partial", attempts[:1], True),
            ("partial", [], False),
            ("unavailable", [], True),
            ("unavailable", attempts, False),
        ):
            with self.subTest(status=status, attempt_count=len(history)):
                self.catalog.update(attempt_observability=status, attempts=history)
                if valid:
                    validate_catalog(self.catalog)
                else:
                    with self.assertRaises(ValidationError):
                        validate_catalog(self.catalog)
        for field in ("attempt_observability", "attempts"):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                catalog = fixture("catalog-v1.1.0.json")
                del catalog[field]
                validate_catalog(catalog)

    def test_attempt_identifiers_are_unique_even_with_different_details(self):
        attempt = self.catalog["attempts"][0]
        self.catalog["attempts"].append(dict(attempt, tool="another.tool"))
        with self.assertRaisesRegex(ValidationError, "Duplicate attempt identifier"):
            validate_catalog(self.catalog)

    def test_attempt_times_use_instants_and_inclusive_execution_bounds(self):
        attempt = self.catalog["attempts"][0]
        attempt.update(started_at="2026-04-01T11:00:00+01:00",
                       completed_at="2026-04-01T09:10:00-01:00")
        validate_catalog(self.catalog)
        for start, end, message in (
            ("09:59:59", "10:01:00", "outside the execution interval"),
            ("10:00:00", "10:10:01", "outside the execution interval"),
            ("10:02:00", "10:01:00", "completion precedes start"),
        ):
            with self.subTest(start=start, end=end), self.assertRaisesRegex(ValidationError, message):
                attempt.update(started_at=f"2026-04-01T{start}Z",
                               completed_at=f"2026-04-01T{end}Z")
                validate_catalog(self.catalog)

    def test_attempt_source_reference_must_resolve_when_present(self):
        self.catalog["attempts"][0]["source_id"] = "sha256:" + "0" * 64
        with self.assertRaisesRegex(ValidationError, "references an unknown source"):
            validate_catalog(self.catalog)

    def test_attempt_schema_rejects_raw_details_and_invalid_fields(self):
        for field, value in (
            ("raw_response", {"body": "opaque"}),
            ("issue_code", "See https://private.example/path"),
            ("tool", "https://private.example/tool"),
            ("started_at", "2026-04-01T10:00:00"),
            ("source_id", None),
        ):
            with self.subTest(field=field), self.assertRaises(ValidationError):
                catalog = copy.deepcopy(self.catalog)
                catalog["attempts"][0][field] = value
                validate_catalog(catalog)
        del self.catalog["attempts"][0]["issue_code"]
        with self.assertRaisesRegex(ValidationError, "'issue_code' is a required property"):
            validate_catalog(self.catalog)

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
