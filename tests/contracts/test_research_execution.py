import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from jsonschema import ValidationError

from contracts.research.execution import begin, build_catalog, validate_for_publication
from contracts.research.persistence import persist_catalog
from contracts.research.validation import artifact_path, validate_catalog
from test_research_contract import FIXTURES, fixture


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.assignment = fixture("assignment.json")
        self.catalog = fixture("catalog-v1.1.0.json")
        self.source = self.catalog["sources"][0]
        self.run = {key: copy.deepcopy(self.catalog[key])
                    for key in ("assignment", "started_at", "execution_id")}
        self.evidence = {key: copy.deepcopy(self.catalog[key]) for key in (
            "sources", "coverage_gaps", "limitations", "attempts", "attempt_observability",
        )}
        for key in ("source_id", "validation_status"):
            del self.evidence["sources"][0][key]
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.destination = self.root / self.catalog["artifact_path"]

    def cli(self, *args, isolated=False):
        options = ["-S"] if isolated else []
        return subprocess.run([sys.executable, *options, "-m", "contracts.research.cli", *args],
                              capture_output=True, text=True, check=False)

    def publish(self):
        return persist_catalog(self.root, self.catalog, self.assignment)

    def test_begin_preserves_independent_snapshot(self):
        original = copy.deepcopy(self.assignment)
        run = begin(self.assignment)
        self.assignment["languages"].append("fr")
        self.assertEqual(run["assignment"], original)
        self.assertEqual(UUID(run["execution_id"]).version, 4)
        self.assertNotEqual(run["execution_id"], begin(original)["execution_id"])
        self.assertTrue(run["started_at"].endswith("Z"))

    def test_snapshot_mismatch_rejected_before_io(self):
        self.catalog["assignment"]["learning_objective"] = "Changed objective"
        with self.assertRaisesRegex(ValidationError, "differs from the original"):
            self.publish()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_build_uses_defaults_and_stable_source_ids(self):
        with patch("contracts.research.execution.utc_now", return_value=self.catalog["completed_at"]):
            first = build_catalog(self.run, self.evidence)
            self.evidence["sources"][0]["verified_url"] = (
                "HTTPS://EXAMPLE.TEST:443/guides/rain?edition=2&locale=en"
            )
            second = build_catalog(self.run, self.evidence)
        self.assertEqual(first, self.catalog)
        self.assertEqual(second["sources"][0]["source_id"], self.source["source_id"])
        self.assertNotIn("source_policy", first["assignment"])
        self.assertEqual(first["effective_preferences"]["source_policy"], "official-first")
        first["effective_preferences"]["languages"].append("fr")
        self.assertEqual(self.run["assignment"]["languages"], ["en", "pt-PT"])

    def test_official_first_rejects_conflicting_policy_and_allows_complements(self):
        with self.assertRaises(ValidationError):
            begin(dict(self.assignment, source_policy="complementary-first"))
        self.source["authority"] = "complementary"
        validate_for_publication(self.catalog, self.assignment)

    def test_complete_retrieval_matches_instant_and_allows_failed_retries(self):
        self.source["retrieved_at"] = "2026-04-01T11:04:00.0+01:00"
        self.catalog["attempts"].append(dict(
            self.catalog["attempts"][1], attempt_id="later-failure",
            started_at="2026-04-01T10:05:00Z", completed_at="2026-04-01T10:06:00Z",
        ))
        validate_for_publication(self.catalog, self.assignment)
        self.source["retrieved_at"] = "2026-04-01T10:04:01Z"
        with self.assertRaisesRegex(ValidationError, "successful retrieval completion"):
            validate_for_publication(self.catalog, self.assignment)
        self.source.update(access_status="blocked", retrieved_at=None)
        with self.assertRaisesRegex(ValidationError, "requires accessible"):
            validate_for_publication(self.catalog, self.assignment)

    def test_search_and_identity_success_cannot_prove_access(self):
        for operation in ("search", "verify-identity"):
            with self.subTest(operation=operation):
                self.catalog["attempts"][-1]["operation"] = operation
                with self.assertRaisesRegex(ValidationError, "require access_status 'blocked'"):
                    validate_for_publication(self.catalog, self.assignment)

    def test_complete_failure_summary_and_ambiguous_tie(self):
        failure = self.catalog["attempts"][1]
        self.catalog["attempts"] = [failure]
        self.source.update(access_status="blocked", retrieved_at=None)
        validate_for_publication(self.catalog, self.assignment)
        self.catalog["attempts"].append(dict(failure, attempt_id="second", issue_code="paywalled"))
        self.source["access_status"] = "unverified"
        validate_for_publication(self.catalog, self.assignment)
        self.catalog["attempts"][-1]["completed_at"] = "2026-04-01T10:05:00Z"
        with self.assertRaisesRegex(ValidationError, "require access_status 'paywalled'"):
            validate_for_publication(self.catalog, self.assignment)

    def test_partial_and_unavailable_allow_independent_access_evidence(self):
        for state, attempts in (("partial", self.catalog["attempts"][:1]), ("unavailable", [])):
            with self.subTest(state=state):
                self.catalog.update(attempt_observability=state, attempts=attempts)
                self.catalog["limitations"] = ["The runtime did not expose retrieval call details."]
                validate_for_publication(self.catalog, self.assignment)
                self.catalog["limitations"] = []
                with self.assertRaisesRegex(ValidationError, "Explain incomplete"):
                    validate_for_publication(self.catalog, self.assignment)

    def test_publication_read_back_and_duplicate_rejection(self):
        self.assertEqual(self.publish(), self.catalog["artifact_path"])
        self.assertEqual(json.loads(self.destination.read_bytes()), self.catalog)
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])
        previous = self.destination.read_bytes()
        self.catalog["limitations"].append("Additional synthetic limitation.")
        with self.assertRaises(FileExistsError):
            self.publish()
        self.assertEqual(self.destination.read_bytes(), previous)

    def test_concurrent_publication_has_one_winner(self):
        def attempt():
            try:
                self.publish()
            except FileExistsError:
                return False
            return True

        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sum(pool.map(lambda _: attempt(), range(4))), 1)
        self.assertEqual(list(self.destination.parent.iterdir()), [self.destination])
        self.assertEqual(json.loads(self.destination.read_bytes()), self.catalog)

    def test_path_traversal_and_invalid_ids(self):
        for assignment_id, execution_id in (("../outside", self.run["execution_id"]),
                                            ("OK", "../outside")):
            with self.assertRaises(ValidationError):
                artifact_path(assignment_id, execution_id)
        self.catalog["artifact_path"] = "../outside.json"
        with self.assertRaises(ValidationError):
            self.publish()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_symlink_workspace_and_parent_are_rejected(self):
        workspace = self.root / "workspace"
        outside = self.root / "outside"
        workspace.mkdir()
        outside.mkdir()
        redirect = self.root / "redirect"
        redirect.symlink_to(workspace, target_is_directory=True)
        with self.assertRaises(OSError):
            persist_catalog(redirect, self.catalog, self.assignment)
        (workspace / "artifacts").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(OSError):
            persist_catalog(workspace, self.catalog, self.assignment)
        self.assertEqual(list(outside.iterdir()), [])

    def test_destination_symlink_and_case_alias_are_rejected(self):
        self.destination.parent.mkdir(parents=True)
        alias = self.destination.with_name(self.destination.name.upper())
        alias.symlink_to(self.root / "outside.json")
        with self.assertRaises(FileExistsError):
            self.publish()
        self.assertTrue(alias.is_symlink())
        self.assertFalse((self.root / "outside.json").exists())

    def test_directory_replacement_detected_before_publication(self):
        real_fsync = os.fsync

        def move_parent(fd):
            if self.destination.parent.exists() and list(self.destination.parent.glob("*.tmp")):
                moved = self.root / "moved"
                self.destination.parent.rename(moved)
                self.destination.parent.mkdir()
            real_fsync(fd)

        with patch("contracts.research.persistence.os.fsync", side_effect=move_parent):
            with self.assertRaisesRegex(OSError, "directory changed"):
                self.publish()
        self.assertFalse(self.destination.exists())
        self.assertEqual(list((self.root / "moved").iterdir()), [])

    def test_invalid_catalog_rejected_before_persistence(self):
        self.source["validation_status"] = "validated"
        with self.assertRaises(ValidationError):
            self.publish()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_read_back_failure_is_reported_without_replacement(self):
        with patch("contracts.research.persistence._verify_artifact", side_effect=OSError("read failure")):
            with self.assertRaisesRegex(OSError, "could not be verified"):
                self.publish()
        self.assertEqual(json.loads(self.destination.read_bytes()), self.catalog)
        with self.assertRaises(FileExistsError):
            self.publish()

    def test_missing_filesystem_support_fails_closed(self):
        with patch("contracts.research.persistence.os.supports_dir_fd", set()):
            with self.assertRaisesRegex(RuntimeError, "descriptor-relative"):
                self.publish()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_cli_legacy_read_only_and_missing_validation_dependency(self):
        historical = self.root / "historical.json"
        historical.write_bytes((FIXTURES / "catalog-v1.0.0.json").read_bytes())
        prior = historical.stat()
        result = self.cli("validate-catalog", str(historical))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {"validated_schema_version": "1.0.0"})
        self.assertEqual(historical.stat().st_mtime_ns, prior.st_mtime_ns)
        self.assertEqual(historical.read_bytes(), (FIXTURES / "catalog-v1.0.0.json").read_bytes())
        check = self.cli("validate-catalog", str(historical), isolated=True)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn("Research utilities unavailable", check.stderr)

    def test_cli_begin_publish_and_read_back(self):
        original = str(FIXTURES / "assignment.json")
        result = self.cli("begin", original)
        self.assertEqual(result.returncode, 0, result.stderr)
        run = json.loads(result.stdout)["run"]
        self.evidence.update(sources=[], attempts=[], attempt_observability="unavailable")
        run_file, evidence_file = self.root / "run.json", self.root / "evidence.json"
        run_file.write_text(json.dumps(run), encoding="utf-8")
        evidence_file.write_text(json.dumps(self.evidence), encoding="utf-8")
        options = ("publish", "--workspace-root", str(self.root), "--run", str(run_file),
                   "--assignment", original, str(evidence_file))
        changed = copy.deepcopy(run)
        changed["assignment"]["learning_objective"] = "Altered objective"
        run_file.write_text(json.dumps(changed), encoding="utf-8")
        failed = self.cli(*options)
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(failed.stdout, "")
        self.assertIn("differs from the original", failed.stderr)
        run_file.write_text(json.dumps(run), encoding="utf-8")
        result = self.cli(*options)
        self.assertEqual(result.returncode, 0, result.stderr)
        saved = self.root / json.loads(result.stdout)["artifact_path"]
        self.assertTrue(json.loads(result.stdout)["verified"])
        self.assertEqual(json.loads(saved.read_bytes())["assignment"], self.assignment)

    def test_publication_requires_exact_producer_identity(self):
        for field, invalid in (
            ("agent_id", "A02"),
            ("skill_name", "alternate-discovery"),
            ("skill_version", "0.2.1"),
        ):
            with self.subTest(field=field):
                catalog = {**self.catalog, field: invalid}
                validate_catalog(catalog, self.assignment)
                with self.assertRaises(ValidationError) as rejected:
                    validate_for_publication(catalog, self.assignment)
                self.assertEqual(list(rejected.exception.path), [field])
                with self.assertRaises(ValidationError):
                    persist_catalog(self.root, catalog, self.assignment)
                self.assertEqual(list(self.root.iterdir()), [])

    def assert_safe_cli_failure(self, result, code, secret_values, *, status=1):
        self.assertEqual(result.returncode, status, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn(code + ":", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        for value in secret_values:
            self.assertNotIn(value, result.stderr)

    def test_cli_schema_errors_omit_sensitive_values_and_unknown_keys(self):
        token = "synthetic-bearer-CR016"
        private_url = "https://private.example.invalid/path"
        username = "synthetic-user-CR016"
        password = "synthetic-password-CR016"
        assignment = self.root / "assignment.json"
        for changes, location, rule in (
            ({"source_policy": f"{private_url}?token={token}"}, "$.source_policy", "const"),
            ({token: f"{username}:{password}"}, "$", "additionalProperties"),
            ({"languages": [f"{private_url}/{password}"]}, "$.languages[0]", "pattern"),
            ({"learning_objective": {"username": username, "password": password}}, "$.learning_objective", "type"),
        ):
            with self.subTest(rule=rule):
                assignment.write_text(json.dumps({**self.assignment, **changes}), encoding="utf-8")
                result = self.cli("begin", str(assignment))
                self.assert_safe_cli_failure(result, "E_SCHEMA", (token, private_url, username, password))
                self.assertIn(f"{location}: failed the {rule} rule", result.stderr)

    def test_cli_domain_errors_omit_identifiers_and_urls(self):
        identifier = "synthetic-token-as-attempt-id"
        attempt = {**self.catalog["attempts"][0], "attempt_id": identifier}
        self.catalog["attempts"] = [attempt, attempt]
        catalog = self.root / "catalog.json"
        catalog.write_text(json.dumps(self.catalog), encoding="utf-8")
        result = self.cli("validate-catalog", str(catalog))
        self.assert_safe_cli_failure(result, "E_VALIDATION", (identifier,))
        self.assertIn("$.attempts[1].attempt_id: Duplicate attempt identifier", result.stderr)

        private_url = "https://user:synthetic-password@private.example.invalid/resource"
        url_input = self.root / "url.json"
        url_input.write_text(json.dumps(private_url), encoding="utf-8")
        result = self.cli("identify", str(url_input))
        self.assert_safe_cli_failure(result, "E_VALIDATION", (private_url, "synthetic-password", "private.example.invalid"))
        self.assertIn("no userinfo", result.stderr)

    def test_cli_usage_and_input_errors_omit_arguments_paths_and_documents(self):
        marker = "synthetic-secret-CR016"
        missing = self.root / marker
        result = self.cli("begin", str(missing))
        self.assert_safe_cli_failure(result, "E_INPUT", (marker, str(self.root)))
        self.assertIn("assignment: Cannot read input", result.stderr)

        malformed = self.root / f"{marker}.json"
        for content, diagnostic in (
            (f'{{"{marker}":'.encode(), "well-formed JSON"),
            (f'{{"{marker}":1,"{marker}":2}}'.encode(), "duplicate keys"),
            (marker.encode() + b"\xff", "UTF-8"),
        ):
            with self.subTest(diagnostic=diagnostic):
                malformed.write_bytes(content)
                result = self.cli("begin", str(malformed))
                self.assert_safe_cli_failure(result, "E_INPUT", (marker, str(self.root)))
                self.assertIn(diagnostic, result.stderr)

        for args in ((marker,), ("utc-now", f"--extra={marker}")):
            result = self.cli(*args)
            self.assert_safe_cli_failure(result, "E_USAGE", (marker,), status=2)

    def test_cli_publication_io_errors_omit_workspace_path(self):
        run_file, evidence_file = self.root / "run.json", self.root / "evidence.json"
        run_file.write_text(json.dumps(self.run), encoding="utf-8")
        evidence_file.write_text(json.dumps(self.evidence), encoding="utf-8")
        marker = "synthetic-private-workspace"
        result = self.cli("publish", "--workspace-root", str(self.root / marker),
                          "--run", str(run_file), "--assignment", str(FIXTURES / "assignment.json"),
                          str(evidence_file))
        self.assert_safe_cli_failure(result, "E_IO", (str(self.root), marker))
        self.assertIn("Check workspace access", result.stderr)
