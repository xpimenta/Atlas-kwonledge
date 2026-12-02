"""Deterministic regressions for the native A01 raw extraction profile."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import ValidationError

from contracts.extraction.contract import Rejected, encode, sha, span
from contracts.extraction.raw import VERSION, artifact_path, prepare, publish, verify
from contracts.research.validation import source_id


ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
RESEARCH = ROOT / "tests/contracts/fixtures"
DATA_CLASS = "authorized-synthetic"
QUOTE = "rainfall depth in millimeters."
STATEMENT = "The guide uses millimeters to measure rainfall depth."


class RawExtractionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.assignment = json.loads((FIXTURES / "assignment.json").read_bytes())
        selection = self.assignment["sources"][0]
        self.ref = selection["evidence_ref"]
        self.catalog = self.write(selection["catalog_path"], (RESEARCH / "catalog-v1.1.0.json").read_bytes())
        self.originals = {selection["catalog_path"]: json.loads((RESEARCH / "assignment.json").read_bytes())}
        self.capture = json.loads((FIXTURES / "authorized-capture.json").read_bytes())
        self.write(self.ref["path"], (FIXTURES / "authorized-capture.json").read_bytes())

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def change_capture(self, **fields):
        self.capture.update(fields)
        data = encode(self.capture)
        self.ref["sha256"] = sha(data)
        self.write(self.ref["path"], data)

    def prepare(self):
        return prepare(self.root, self.assignment, self.originals, DATA_CLASS)

    def draft(self, request, **changes):
        candidate = {
            "selection": 0, "kind": "claim", "language": "en", "text": STATEMENT,
            "qualifiers": [{"kind": "condition", "text": "Applies to staffed surveys."}],
            "limitations": ["Unstaffed surveys are outside the cited scope."], "uncertainty": None,
            "evidence_quotes": [QUOTE], **changes,
        }
        return {"contract_version": VERSION, "input_sha256": request["input_sha256"],
                "candidates": [candidate], "coverage_gaps": [], "apparent_contradictions": []}

    def test_cli_publication_and_fresh_process_verification_with_unicode(self):
        self.change_capture(text="☔️ e\u0301 — " + self.capture["text"])
        options = [
            "--workspace-root", str(self.root),
            "--assignment", str(self.write("assignment.json", encode(self.assignment))),
            "--originals", str(self.write("originals.json", encode(self.originals))), "--data-class", DATA_CLASS,
        ]

        def invoke(command, *args, data=b""):
            return subprocess.run(
                [sys.executable, "-B", "-m", "contracts.extraction.raw", command, *options, *args],
                cwd=ROOT, input=data, capture_output=True, check=True,
            ).stdout

        request = json.loads(invoke("prepare"))
        receipt = json.loads(invoke("publish", data=encode(self.draft(request))))
        self.assertEqual(receipt, json.loads(invoke("verify", "--artifact-sha256", receipt["artifact_sha256"])))
        encoded = (self.root / receipt["artifact_path"]).read_bytes()
        batch = json.loads(encoded)
        candidate = batch["candidates"][0]
        evidence = candidate["evidence"][0]
        self.assertEqual("unvalidated", candidate["validation_status"])
        self.assertEqual(QUOTE, span(self.capture["text"], evidence["locator"]))
        self.assertEqual(evidence["locator"]["start"], self.capture["text"].index(QUOTE))
        self.assertEqual(sha(QUOTE.encode()), evidence["span_sha256"])
        self.assertEqual(sha(self.capture["text"].encode()), candidate["source_sha256"])
        self.assertEqual(self.ref, batch["sources"][0]["selection"]["evidence_ref"])
        self.assertNotIn(QUOTE.encode(), encoded)
        self.assertEqual("ready", receipt["outcome"])

    def test_missing_ambiguous_and_normalized_quotes_rejected_before_publication(self):
        self.change_capture(text="Café ou Cafe\u0301? " + QUOTE + " Also " + QUOTE)
        request = self.prepare()
        for quote in ("invented passage", QUOTE, "CAFÉ", "Cafe"):
            with self.subTest(quote=quote):
                # "Cafe" itself is a contiguous prefix of the decomposed string.
                citation = quote + "?" if quote == "Cafe" else quote
                with self.assertRaisesRegex(Rejected, "E_EVIDENCE_QUOTE"):
                    publish(self.root, request, self.draft(request, evidence_quotes=[citation]))
        self.assertFalse((self.root / "artifacts/extraction").exists())
        precise = self.draft(request, evidence_quotes=["Also " + QUOTE])
        self.assertEqual(1, publish(self.root, request, precise)["candidate_count"])

    def test_source_authorization_binding_and_capture_limits_fail_closed(self):
        with self.assertRaisesRegex(Rejected, "E_DATA_CLASS"):
            prepare(self.root, self.assignment, self.originals, "private")
        with self.assertRaisesRegex(Rejected, "E_ORIGINAL_ASSIGNMENT"):
            prepare(self.root, self.assignment, {}, DATA_CLASS)
        self.assignment["policy"]["limits"]["evidence_view_bytes"] = 20
        with self.assertRaisesRegex(Rejected, "E_OBSERVED_LIMIT"):
            self.prepare()
        self.assignment["policy"]["limits"]["evidence_view_bytes"] = 24000
        self.change_capture(origin={"url": "https://example.test/other", "redirects": []})
        with self.assertRaisesRegex(Rejected, "E_IDENTITY"):
            self.prepare()
        self.write(self.ref["path"], b"tampered")
        with self.assertRaisesRegex(Rejected, "E_CAPTURE_DIGEST"):
            self.prepare()
        self.catalog.write_bytes(self.catalog.read_bytes() + b"\n")
        with self.assertRaisesRegex(Rejected, "E_CATALOG_DIGEST"):
            self.prepare()

    def test_citation_must_occur_in_the_selected_source(self):
        catalog = json.loads(self.catalog.read_bytes())
        url = "https://example.test/guides/gauges"
        identifier = source_id(url)
        catalog["sources"].append({
            **catalog["sources"][0], "source_id": identifier, "url": url, "verified_url": url,
        })
        catalog["attempts"].append({
            **catalog["attempts"][-1], "source_id": identifier, "attempt_id": "retrieve-3",
        })
        catalog_bytes = encode(catalog)
        self.catalog.write_bytes(catalog_bytes)
        first = self.assignment["sources"][0]
        first["catalog_sha256"] = sha(catalog_bytes)
        source_text = "Early analog instruments measured water levels by float displacement."
        capture_bytes = encode({
            **self.capture, "source_id": identifier, "origin": {"url": url, "redirects": []},
            "text": source_text, "coverage": "partial",
        })
        capture_path = "runtime/authorized-evidence/gauges.json"
        self.write(capture_path, capture_bytes)
        self.assignment["sources"].append({
            **first, "source_id": identifier,
            "evidence_ref": {"path": capture_path, "sha256": sha(capture_bytes)},
        })
        request = self.prepare()
        with self.assertRaisesRegex(Rejected, "E_EVIDENCE_QUOTE"):
            publish(self.root, request, self.draft(request, selection=1))
        draft = self.draft(request)
        draft["candidates"].append(self.draft(
            request, selection=1, text="Some analog gauges relied on floats.",
            qualifiers=[], limitations=[], evidence_quotes=["float displacement."],
        )["candidates"][0])
        receipt = publish(self.root, request, draft)
        batch = json.loads((self.root / receipt["artifact_path"]).read_bytes())
        self.assertEqual("partial", receipt["outcome"])
        self.assertEqual([], batch["uncovered_selections"])
        candidate = batch["candidates"][1]
        self.assertEqual(identifier, candidate["source_id"])
        self.assertEqual(sha(source_text.encode()), candidate["source_sha256"])
        self.assertEqual(receipt, verify(self.root, request, receipt["artifact_sha256"]))

    def test_digest_replay_and_offsets_cannot_be_substituted(self):
        request = self.prepare()
        draft = self.draft(request)
        receipt = publish(self.root, request, draft)
        digest = receipt["artifact_sha256"]
        self.assignment["scope"] = "A different scope."
        with self.assertRaisesRegex(Rejected, "E_INPUT_BINDING"):
            publish(self.root, self.prepare(), draft)
        with self.assertRaisesRegex(Rejected, "E_INPUT_BINDING"):
            verify(self.root, self.prepare(), digest)
        path = self.root / receipt["artifact_path"]
        original = path.read_bytes()
        path.write_bytes(original + b"\n")
        with self.assertRaisesRegex(Rejected, "E_ARTIFACT_DIGEST"):
            verify(self.root, request, digest)
        with self.assertRaisesRegex(Rejected, "E_ARTIFACT_COLLISION"):
            publish(self.root, request, draft)

        for start, code in ((0, "E_EVIDENCE_DIGEST"), (900, "E_LOCATOR")):
            with self.subTest(start=start):
                batch = json.loads(original)
                location = batch["candidates"][0]["evidence"][0]["locator"]
                location.update(start=start, end=start + len(QUOTE))
                altered = encode(batch)
                self.write(artifact_path(self.assignment["assignment_id"], sha(altered)), altered)
                with self.assertRaisesRegex(Rejected, code):
                    verify(self.root, request, sha(altered))

    def test_revision_and_idempotent_concurrent_replay(self):
        request = self.prepare()
        draft = self.draft(request)
        with ThreadPoolExecutor(max_workers=2) as pool:
            receipts = list(pool.map(lambda _: publish(self.root, request, draft), range(2)))
        self.assertEqual(receipts[0], receipts[1])
        first = json.loads((self.root / receipts[0]["artifact_path"]).read_bytes())["candidates"][0]
        updated = publish(self.root, request, self.draft(request, uncertainty="The instrument is unspecified."))
        second = json.loads((self.root / updated["artifact_path"]).read_bytes())["candidates"][0]
        self.assertEqual(first["candidate_id"], second["candidate_id"])
        self.assertNotEqual(first["revision_id"], second["revision_id"])
        self.assertNotEqual(receipts[0]["artifact_path"], updated["artifact_path"])

    def test_gaps_contradictions_and_semantic_responsibility(self):
        request = self.prepare()
        draft = self.draft(request, text="The guide measures rainfall in liters.")
        draft["candidates"].append(self.draft(request)["candidates"][0])
        draft["apparent_contradictions"] = [{"left": 1, "right": 0, "reason": "The statements give different units."}]
        draft["coverage_gaps"] = ["Measurement frequency is unspecified."]
        receipt = publish(self.root, request, draft)
        batch = json.loads((self.root / receipt["artifact_path"]).read_bytes())
        self.assertEqual("partial", receipt["outcome"])
        ids = {candidate["candidate_id"] for candidate in batch["candidates"]}
        self.assertEqual(ids, {batch["apparent_contradictions"][0][key] for key in ("left", "right")})
        self.assertTrue(all(candidate["validation_status"] == "unvalidated" for candidate in batch["candidates"]))
        self.assertEqual(receipt, verify(self.root, request, receipt["artifact_sha256"]))
        draft["apparent_contradictions"][0]["left"] = 2
        with self.assertRaisesRegex(Rejected, "E_CONTRADICTION"):
            publish(self.root, request, draft)
        draft.update(candidates=[], apparent_contradictions=[])
        empty = publish(self.root, request, draft)
        self.assertEqual("empty", empty["outcome"])
        self.assertEqual([0], json.loads((self.root / empty["artifact_path"]).read_bytes())["uncovered_selections"])

    def test_schema_review_state_and_excerpt_limit(self):
        self.assignment["policy"]["limits"]["excerpt_bytes"] = 15
        request = self.prepare()
        draft = self.draft(request)
        with self.assertRaisesRegex(Rejected, "E_EXCERPT_LIMIT"):
            publish(self.root, request, draft)
        with self.assertRaises(ValidationError):
            publish(self.root, request, self.draft(request, validation_status="approved"))
        with self.assertRaises(ValidationError):
            publish(self.root, request, self.draft(request, selection=True))
        stale_version = deepcopy(draft)
        stale_version["contract_version"] = "0.1.0"
        with self.assertRaises(ValidationError):
            publish(self.root, request, stale_version)
