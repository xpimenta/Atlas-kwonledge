"""Offline behavior of the A02 contract and CLI with synthetic review drafts."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import ValidationError

from contracts.extraction import raw
from contracts.extraction.contract import Rejected, encode, sha, span
from contracts.review import knowledge

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "tests/extraction/fixtures"
RESEARCH = ROOT / "tests/contracts/fixtures"
DATA_CLASS = "authorized-synthetic"
QUOTE = "During staffed surveys, the guide records rainfall depth in millimeters."


class KnowledgeReviewTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.assignment = json.loads((FIXTURES / "assignment.json").read_bytes())
        selection = self.assignment["sources"][0]
        self.capture_ref = selection["evidence_ref"]
        self.write(selection["catalog_path"], (RESEARCH / "catalog-v1.1.0.json").read_bytes())
        self.originals = {selection["catalog_path"]: json.loads((RESEARCH / "assignment.json").read_bytes())}
        self.capture = self.write(self.capture_ref["path"], (FIXTURES / "authorized-capture.json").read_bytes())
        self.authorization = self.raw_candidate()

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def raw_candidate(self, *, competing=False, **overrides):
        inputs = raw.prepare(self.root, self.assignment, self.originals, DATA_CLASS)
        candidate = {
            "selection": 0, "kind": "claim", "language": "en",
            "text": "The guide uses millimeters to measure rainfall depth.",
            "qualifiers": [{"kind": "condition", "text": "Applies to staffed surveys."}],
            "limitations": ["Unstaffed surveys are outside the cited scope."], "uncertainty": None,
            "evidence_quotes": [QUOTE], **overrides,
        }
        candidates, flags = [candidate], []
        if competing:
            candidates.append({**candidate, "text": "The guide expresses the measurement in centimeters."})
            flags.append({"left": 0, "right": 1, "reason": "The reported units differ."})
        receipt = raw.publish(self.root, inputs, {
            "contract_version": raw.VERSION, "input_sha256": inputs["input_sha256"],
            "candidates": candidates, "coverage_gaps": [], "apparent_contradictions": flags,
        })
        batch = raw.load_verified_batch(self.root, inputs, receipt["artifact_sha256"])
        target = batch["candidates"][0]
        return {
            "contract_version": knowledge.VERSION, "artifact_sha256": receipt["artifact_sha256"],
            "candidate_id": target["candidate_id"], "revision_id": target["revision_id"],
            "as_of": "2026-07-01", "risk": "standard",
        }

    def prepare(self, **overrides):
        return knowledge.prepare(
            self.root, self.assignment, self.originals, DATA_CLASS, {**self.authorization, **overrides},
        )

    def draft(self, request):
        explanations = {
            "/candidate/qualifiers/0": "The condition limits the measurement to staffed surveys.",
            "/candidate/limitations/0": "The passage does not extend the measure to unstaffed surveys.",
        }
        return {
            "contract_version": knowledge.VERSION, "input_sha256": request["input_sha256"],
            "fidelity": {"status": "supported", "rationale": "The description preserves the stated survey condition."},
            "technical": {
                "status": "supported", "rationale": "Depth is expressed as a length in the authorized guide.",
                "currency": "supported", "applicability": "supported", "material_qualifiers": "supported",
                "contradictions": "supported", "additional_verification_needed": False,
                "evidence_quotes": [{"selection": 0, "quote": QUOTE}],
            },
            "field_assessments": {
                target: {
                    "fidelity": "supported", "technical": "supported", "evidence_indexes": [0],
                    "rationale": explanations.get(target, "The cited scope supports the assessed field."),
                }
                for target in request["assessment_targets"]
            },
            "disposition": "approved", "decision_reason": "Use is limited to the guide and staffed surveys.",
        }

    def test_cli_verified_approval_recovery_and_raw_artifact_preservation(self):
        options = [
            "--workspace-root", str(self.root),
            "--assignment", str(self.write("assignment.json", encode(self.assignment))),
            "--originals", str(self.write("originals.json", encode(self.originals))), "--data-class", DATA_CLASS,
            "--authorization", str(self.write("authorization.json", encode(self.authorization))),
        ]

        def invoke(command, *args, data=b""):
            return json.loads(subprocess.run(
                [sys.executable, "-B", "-m", "contracts.review.knowledge", command, *options, *args],
                cwd=ROOT, input=data, capture_output=True, check=True,
            ).stdout)

        request = invoke("prepare")
        source_path = self.root / request["subject"]["artifact_path"]
        original = source_path.read_bytes()
        self.assertEqual([QUOTE], request["evidence_passages"])
        receipt = invoke("publish", data=encode(self.draft(request)))
        self.assertEqual("approved", receipt["disposition"])
        self.assertEqual(receipt, invoke("verify", "--review-sha256", receipt["review_sha256"]))
        self.assertEqual({"existing_review": receipt}, invoke("prepare"))
        review_bytes = (self.root / receipt["review_path"]).read_bytes()
        review = json.loads(review_bytes)
        evidence = review["technical"]["evidence"][0]
        self.assertEqual(sha(QUOTE.encode()), evidence["span_sha256"])
        self.assertEqual(QUOTE, span(request["sources"][0]["text"], evidence["locator"]))
        self.assertEqual(request["subject"], review["subject"])
        self.assertNotIn(QUOTE.encode(), review_bytes)
        self.assertEqual(original, source_path.read_bytes())

    def test_fidelity_alone_or_missing_technical_evidence_cannot_approve(self):
        request = self.prepare()
        for field in knowledge.TECHNICAL_CHECKS:
            with self.subTest(field=field):
                draft = self.draft(request)
                draft["technical"][field] = "insufficient"
                with self.assertRaisesRegex(Rejected, "E_APPROVAL_EVIDENCE"):
                    knowledge.publish(self.root, request, draft)
        request = self.prepare(**self.raw_candidate(qualifiers=[], limitations=[]))
        draft = self.draft(request)
        draft["technical"]["evidence_quotes"] = []
        with self.assertRaisesRegex(Rejected, "E_APPROVAL_EVIDENCE"):
            knowledge.publish(self.root, request, draft)
        self.assertFalse((self.root / "artifacts/review").exists())

    def test_additional_verification_from_authorization_or_review_blocks_approval(self):
        for risk, discovered in (("additional-verification-required", False), ("standard", True)):
            with self.subTest(risk=risk):
                request = self.prepare(risk=risk)
                draft = self.draft(request)
                draft["technical"]["additional_verification_needed"] = discovered
                with self.assertRaisesRegex(Rejected, "E_ADDITIONAL_VERIFICATION"):
                    knowledge.publish(self.root, request, draft)
                draft.update(disposition="disputed", decision_reason="Await the required additional review.")
                self.assertEqual("disputed", knowledge.publish(self.root, request, draft)["disposition"])

    def test_correction_and_rejection_are_separate_from_fidelity(self):
        request = self.prepare(**self.raw_candidate(qualifiers=[], limitations=[]))
        correction = self.draft(request)
        correction["fidelity"] = {"status": "unsupported", "rationale": "The candidate omits the survey condition."}
        correction["technical"]["material_qualifiers"] = "unsupported"
        correction.update(disposition="correction_required", decision_reason="Limit the use to staffed surveys.")
        self.assertEqual("correction_required", knowledge.publish(self.root, request, correction)["disposition"])

        incorrect_quote = "According to the guide, a meter contains ten centimeters."
        capture = json.loads(self.capture.read_bytes())
        capture_bytes = encode({**capture, "text": incorrect_quote})
        self.capture.write_bytes(capture_bytes)
        self.capture_ref["sha256"] = sha(capture_bytes)
        request = self.prepare(**self.raw_candidate(
            text="The guide equates one meter to 10 centimeters.", qualifiers=[], limitations=[],
            evidence_quotes=[incorrect_quote],
        ))
        rejected = self.draft(request)
        rejected["fidelity"]["rationale"] = "The candidate preserves the guide's stated conversion."
        rejected["technical"].update(
            status="unsupported", rationale="The SI conversion is 100 centimeters per meter.",
            evidence_quotes=[],
        )
        rejected.update(disposition="rejected", decision_reason="The stated conversion is incorrect.")
        self.assertEqual("rejected", knowledge.publish(self.root, request, rejected)["disposition"])
        record = knowledge.project(request, rejected)
        self.assertEqual("supported", record["fidelity"]["status"])
        self.assertEqual("unsupported", record["technical"]["status"])

    def test_new_artifact_requires_fresh_review_even_for_same_candidate_revision(self):
        original = self.prepare()
        revised = self.prepare(**self.raw_candidate(competing=True))
        self.assertEqual(original["subject"]["revision_id"], revised["subject"]["revision_id"])
        self.assertNotEqual(original["subject"]["artifact_sha256"], revised["subject"]["artifact_sha256"])
        self.assertNotEqual(knowledge.artifact_path(original), knowledge.artifact_path(revised))
        self.assertEqual(1, len(revised["competing_candidates"]))
        self.assertEqual(revised["apparent_contradictions"][0]["right"],
                         revised["competing_candidates"][0]["candidate_id"])
        with self.assertRaisesRegex(Rejected, "E_REVIEW_BINDING"):
            knowledge.publish(self.root, revised, self.draft(original))
        draft = self.draft(revised)
        draft["field_assessments"]["/apparent_contradictions/0"].update(
            technical="insufficient", rationale="The competing unit cannot be explained within this scope.",
        )
        with self.assertRaisesRegex(Rejected, "E_APPROVAL_EVIDENCE"):
            knowledge.publish(self.root, revised, draft)
        draft.update(disposition="disputed", decision_reason="Resolve the conflicting units.")
        self.assertEqual("disputed", knowledge.publish(self.root, revised, draft)["disposition"])

    def test_contradictory_rainfall_candidate_requires_explicit_assessment_and_cannot_pass_unresolved(self):
        request = self.prepare(**self.raw_candidate(
            limitations=["The stated unit excludes staffed surveys."],
            uncertainty="The cited measurement unit could be centimeters.",
        ))
        limitation = "/candidate/limitations/0"
        uncertainty = "/candidate/uncertainty"
        self.assertEqual({"/candidate/qualifiers/0", limitation, uncertainty}, set(request["assessment_targets"]))
        draft = self.draft(request)
        assessments = draft.pop("field_assessments")
        with self.assertRaises(ValidationError):
            knowledge.publish(self.root, request, draft)
        for missing in assessments:
            with self.subTest(missing=missing):
                draft["field_assessments"] = {key: value for key, value in assessments.items() if key != missing}
                with self.assertRaisesRegex(Rejected, "E_FIELD_COVERAGE"):
                    knowledge.publish(self.root, request, draft)
        draft["field_assessments"] = assessments
        assessments[limitation].update(
            fidelity="unsupported", technical="unsupported", rationale="The limit reverses the survey condition.",
        )
        assessments[uncertainty].update(
            fidelity="unsupported", technical="insufficient", rationale="The candidate leaves the unit unresolved.",
        )
        assessments[limitation]["evidence_indexes"] = [1]
        with self.assertRaisesRegex(Rejected, "E_FIELD_EVIDENCE"):
            knowledge.publish(self.root, request, draft)
        assessments[limitation]["evidence_indexes"] = []
        with self.assertRaisesRegex(Rejected, "E_FIELD_EVIDENCE"):
            knowledge.publish(self.root, request, draft)
        assessments[limitation]["evidence_indexes"] = [0]
        limitation_review = assessments[limitation]
        assessments[limitation] = {**limitation_review, "fidelity": "supported", "technical": "supported"}
        assessments[uncertainty]["fidelity"] = "supported"
        with self.assertRaisesRegex(Rejected, "E_APPROVAL_EVIDENCE"):
            knowledge.publish(self.root, request, draft)
        assessments[limitation] = limitation_review
        assessments[uncertainty]["fidelity"] = "unsupported"
        with self.assertRaisesRegex(Rejected, "E_APPROVAL_EVIDENCE"):
            knowledge.publish(self.root, request, draft)
        self.assertFalse((self.root / "artifacts/review").exists())
        draft.update(disposition="disputed", decision_reason="Resolve the reversed survey condition and unit.")
        receipt = knowledge.publish(self.root, request, draft)
        self.assertEqual("disputed", receipt["disposition"])
        self.assertEqual(receipt, knowledge.verify(self.root, request, receipt["review_sha256"]))

    def test_coherent_candidate_can_be_approved_with_evidence_for_each_field(self):
        request = self.prepare(**self.raw_candidate(uncertainty="The instrument is unspecified."))
        draft = self.draft(request)
        draft["technical"]["evidence_quotes"].insert(0, {"selection": 0, "quote": "millimeters."})
        draft["field_assessments"]["/candidate/qualifiers/0"]["evidence_indexes"] = [0, 1]
        draft["field_assessments"]["/candidate/limitations/0"]["evidence_indexes"] = [1]
        draft["field_assessments"]["/candidate/uncertainty"].update(
            rationale="The passage leaves the instrument open, which does not affect the stated unit.",
            evidence_indexes=[1],
        )
        receipt = knowledge.publish(self.root, request, draft)
        self.assertEqual("approved", receipt["disposition"])
        record = json.loads((self.root / receipt["review_path"]).read_bytes())
        for field in ("/candidate/limitations/0", "/candidate/uncertainty"):
            index, = record["field_assessments"][field]["evidence_indexes"]
            ref = record["technical"]["evidence"][index]
            self.assertEqual(QUOTE, span(request["sources"][0]["text"], ref["locator"]))
        self.assertEqual(receipt, knowledge.verify(self.root, request, receipt["review_sha256"]))
        self.assertEqual(receipt, knowledge.publish(self.root, request, draft))

    def test_forged_citations_and_inconsistent_dispositions_are_rejected(self):
        request = self.prepare()
        draft = self.draft(request)
        draft["technical"]["evidence_quotes"][0]["quote"] = "Fabricated citation"
        with self.assertRaisesRegex(Rejected, "E_EVIDENCE_QUOTE"):
            knowledge.publish(self.root, request, draft)
        draft["technical"]["evidence_quotes"][0]["selection"] = 1
        with self.assertRaisesRegex(Rejected, "E_TECHNICAL_SOURCE"):
            knowledge.publish(self.root, request, draft)
        for disposition, code in (("rejected", "E_ADVERSE_DISPOSITION"),
                                  ("disputed", "E_DISPUTED_DISPOSITION")):
            draft = self.draft(request)
            draft["disposition"] = disposition
            with self.assertRaisesRegex(Rejected, code):
                knowledge.publish(self.root, request, draft)

    def test_authorization_and_revision_binding_and_capture_integrity(self):
        request = self.prepare()
        draft = self.draft(request)
        with self.assertRaisesRegex(Rejected, "E_REVIEW_CANDIDATE"):
            self.prepare(candidate_id="0" * 64)
        with self.assertRaises(ValidationError):
            self.prepare(risk="unknown")
        with self.assertRaisesRegex(Rejected, "E_DATA_CLASS"):
            knowledge.prepare(self.root, self.assignment, self.originals, "private", self.authorization)

        original_receipt = knowledge.publish(self.root, request, draft)
        changed = self.raw_candidate(evidence_quotes=["rainfall depth in millimeters."])
        self.assertEqual(self.authorization["candidate_id"], changed["candidate_id"])
        self.assertNotEqual(self.authorization["revision_id"], changed["revision_id"])
        with self.assertRaisesRegex(Rejected, "E_REVIEW_REVISION"):
            self.prepare(artifact_sha256=changed["artifact_sha256"])
        revised = self.prepare(**changed)
        with self.assertRaisesRegex(Rejected, "E_REVIEW_BINDING"):
            knowledge.publish(self.root, revised, draft)
        with self.assertRaises(FileNotFoundError):
            knowledge.verify(self.root, revised, original_receipt["review_sha256"])
        self.assertNotEqual(original_receipt["review_path"],
                            knowledge.publish(self.root, revised, self.draft(revised))["review_path"])

        raw_path = self.root / request["subject"]["artifact_path"]
        original = raw_path.read_bytes()
        raw_path.write_bytes(original + b"\n")
        with self.assertRaisesRegex(Rejected, "E_ARTIFACT_DIGEST"):
            self.prepare()
        raw_path.write_bytes(original)
        self.capture.unlink()
        with self.assertRaises(FileNotFoundError):
            self.prepare()
        self.capture.write_bytes(b"{}")
        with self.assertRaisesRegex(Rejected, "E_CAPTURE_DIGEST"):
            self.prepare()

    def test_concurrent_replay_collision_and_persisted_evidence_tampering(self):
        request = self.prepare()
        draft = self.draft(request)
        with ThreadPoolExecutor(max_workers=2) as pool:
            receipts = list(pool.map(lambda _: knowledge.publish(self.root, request, draft), range(2)))
        self.assertEqual(receipts[0], receipts[1])
        revised_draft = {**draft, "decision_reason": "A different rationale for this same request."}
        with self.assertRaisesRegex(Rejected, "E_REVIEW_COLLISION"):
            knowledge.publish(self.root, request, revised_draft)

        path = self.root / receipts[0]["review_path"]
        original = path.read_bytes()
        record = json.loads(original)
        record["technical"]["evidence"][0]["locator"]["end"] -= 1
        path.write_bytes(encode(record))
        with self.assertRaisesRegex(Rejected, "E_REVIEW_DIGEST"):
            knowledge.verify(self.root, request, receipts[0]["review_sha256"])
        with self.assertRaisesRegex(Rejected, "E_EVIDENCE_DIGEST"):
            knowledge.verify(self.root, request)
