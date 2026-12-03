"""Offline publication and CLI recovery with a synthetic AI-901 candidate."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from contracts.curriculum import publication
from contracts.extraction import raw
from contracts.extraction.contract import Rejected, encode, sha
from contracts.research.validation import source_id
from contracts.review import knowledge

ROOT = Path(__file__).resolve().parents[2]
DATA_CLASS = "authorized-synthetic"
SCOPE = "AI-901 / Identify AI workloads / speech capabilities"
GOAL = "Identify capabilities of speech recognition and speech synthesis."
QUOTE = "In the sample workflow, the speech recognizer transcribes a recorded utterance into text."


def fixture(name):
    return json.loads((ROOT / "tests" / name).read_bytes())


class PublicationTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        assignment = fixture("extraction/fixtures/assignment.json")
        assignment.update(assignment_id="EXT-AI901-SYNTHETIC", scope=SCOPE, learning_objective=GOAL)
        selection = assignment["sources"][0]
        capture = fixture("extraction/fixtures/authorized-capture.json")
        url = "https://example.test/guides/synthetic-speech"
        identity = source_id(url)
        capture.update(source_id=identity, origin={"url": url, "redirects": []}, text=QUOTE)
        capture_path = "runtime/authorized-evidence/synthetic-speech.json"
        selection.update(source_id=identity,
                         evidence_ref={"path": capture_path, "sha256": self.write(capture_path, capture)})

        catalog = fixture("contracts/fixtures/catalog-v1.1.0.json")
        catalog["assignment"]["learning_objective"] = GOAL
        catalog["sources"][0].update(source_id=identity, url=url, verified_url=url, title="Synthetic Speech Guide",
                                     identity_evidence="The synthetic source uses its declared URL.",
                                     relevance="Explains transcription in a sample workflow.")
        for attempt in catalog["attempts"]:
            if "source_id" in attempt:
                attempt["source_id"] = identity
        selection["catalog_sha256"] = self.write(selection["catalog_path"], catalog)
        originals = {selection["catalog_path"]: catalog["assignment"]}
        raw_request = raw.prepare(self.root, assignment, originals, DATA_CLASS)
        candidate = {
            "selection": 0, "kind": "example", "language": "en",
            "text": "The example uses speech recognition to generate a transcript.",
            "qualifiers": [{"kind": "condition", "text": "The input is a recording."}],
            "limitations": ["The example only illustrates recognition."], "uncertainty": None,
            "evidence_quotes": [QUOTE],
        }
        receipt = raw.publish(self.root, raw_request, {
            "contract_version": raw.VERSION, "input_sha256": raw_request["input_sha256"],
            "candidates": [candidate], "coverage_gaps": ["No speech synthesis example was supplied."],
            "apparent_contradictions": [],
        })
        batch = raw.load_verified_batch(self.root, raw_request, receipt["artifact_sha256"])
        target = batch["candidates"][0]
        self.review_auth = {
            "contract_version": knowledge.VERSION, "artifact_sha256": receipt["artifact_sha256"],
            "candidate_id": target["candidate_id"], "revision_id": target["revision_id"],
            "as_of": "2026-07-01", "risk": "standard",
        }
        self.request = knowledge.prepare(self.root, assignment, originals, DATA_CLASS, self.review_auth)
        self.options = [
            "--workspace-root", str(self.root), "--data-class", DATA_CLASS,
            "--assignment", str(self.root / "assignment.json"), "--originals", str(self.root / "originals.json"),
            "--review-authorization", str(self.root / "review-authorization.json"),
        ]
        for path, data in (("assignment.json", assignment), ("originals.json", originals),
                           ("review-authorization.json", self.review_auth)):
            self.write(path, data)

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        encoded = encode(data)
        path.write_bytes(encoded)
        return sha(encoded)

    def invoke(self, command, digest, *args, data=b"", error=None):
        completed = subprocess.run(
            [sys.executable, "-B", "-m", "contracts.curriculum.publication", command, *self.options,
             "--review-sha256", digest, *args],
            cwd=ROOT, input=data, capture_output=True, timeout=15,
        )
        if error is not None:
            self.assertEqual(1, completed.returncode, completed.stderr)
            self.assertIn(error.encode(), completed.stderr)
            self.assertEqual(b"", completed.stdout)
            return
        self.assertEqual(0, completed.returncode, completed.stderr)
        return json.loads(completed.stdout)

    def review(self, disposition="approved"):
        status = {"disputed": "insufficient", "rejected": "unsupported",
                  "correction_required": "unsupported"}.get(disposition, "supported")
        draft = {
            "contract_version": knowledge.VERSION, "input_sha256": self.request["input_sha256"],
            "fidelity": {"status": status, "rationale": "The finding applies to the sample workflow."},
            "technical": {
                **dict.fromkeys(knowledge.TECHNICAL_CHECKS, "supported"),
                "rationale": "The sample uses speech recognition on recorded input.",
                "additional_verification_needed": False, "evidence_quotes": [{"selection": 0, "quote": QUOTE}],
            },
            "field_assessments": {
                target: {"fidelity": status, "technical": "supported", "evidence_indexes": [0],
                         "rationale": "This field concerns the example's scope."}
                for target in self.request["assessment_targets"]
            },
            "disposition": disposition, "decision_reason": "This decision addresses the sample workflow.",
        }
        return knowledge.publish(self.root, self.request, draft)

    def authorize_curriculum(self, validated):
        return {
            "contract_version": publication.VERSION,
            "validated_sha256": validated["artifact_sha256"],
            "scope": self.request["scope"],
            "competency": {
                "exam": "AI-901",
                "guide_url": "https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-901",
                "effective_date": "2026-04-15", "section": "Identify AI workloads",
            },
            "objectives": {
                "recognition": {"statement": "Identify features of speech recognition.", "prerequisites": [
                    "Distinguish spoken audio from written text.",
                ]},
                "synthesis": {"statement": "Identify features of speech synthesis.", "prerequisites": []},
            },
        }

    def draft(self, request):
        return {
            "contract_version": publication.VERSION, "input_sha256": request["input_sha256"],
            "assessments": {
                "recognition": {"contribution": "Illustrates transcription from a recording.",
                                "gap": "Live input and recognition features beyond transcription remain unaddressed."},
                "synthesis": {"contribution": None, "gap": "Speech synthesis requires a separate validated example."},
            },
        }

    def test_cli_publication_lineage_and_fresh_process_recovery(self):
        review = self.review()
        digest = review["review_sha256"]
        prior = {self.request["subject"]["artifact_path"], review["review_path"]}
        before = {path: (self.root / path).read_bytes() for path in prior}
        validated = self.invoke("publish-knowledge", digest)
        validated_bytes = (self.root / validated["artifact_path"]).read_bytes()
        record = json.loads(validated_bytes)
        self.assertEqual(validated["artifact_sha256"], sha(validated_bytes))
        self.assertNotIn(QUOTE.encode(), validated_bytes)
        self.assertEqual(self.request["candidate"], record["raw_candidate"])
        self.assertEqual(review["subject"], record["subject"])
        self.assertEqual(review["review_sha256"], record["review"]["review_sha256"])
        self.assertEqual(json.loads(before[review["review_path"]])["technical"]["evidence"],
                         record["technical_evidence"])
        self.assertEqual(validated, self.invoke("verify-knowledge", digest, "--artifact-sha256",
                                               validated["artifact_sha256"]))
        self.assertEqual(validated, self.invoke("publish-knowledge", digest))

        authorization = self.authorize_curriculum(validated)
        self.write("curriculum.json", authorization)
        args = ("--curriculum-authorization", str(self.root / "curriculum.json"))
        request = self.invoke("prepare", digest, *args)
        self.assertEqual(record, request["validated_knowledge"])
        self.assertNotIn(QUOTE, json.dumps(request))
        draft = self.draft(request)
        published = self.invoke("publish", digest, *args, data=encode(draft))
        result = json.loads((self.root / published["artifact_path"]).read_bytes())
        self.assertEqual(authorization, result["authorization"])
        self.assertEqual(validated["artifact_path"], result["validated_path"])
        self.assertEqual(self.request["coverage_gaps"], result["raw_coverage_gaps"])
        self.assertEqual(draft["assessments"], result["assessments"])
        self.assertEqual("partial", result["coverage"])
        self.assertEqual(published, self.invoke("verify", digest, *args, "--artifact-sha256",
                                               published["artifact_sha256"]))
        self.assertEqual({"existing_curriculum": published}, self.invoke("prepare", digest, *args))
        self.assertEqual(published, self.invoke("publish", digest, *args, data=encode(draft)))
        self.invoke("publish", digest, *args, data=encode({**draft, "coverage": "complete"}), error="E_SCHEMA")
        draft["assessments"]["recognition"]["gap"] = "Live recognition remains outside this example."
        self.invoke("publish", digest, *args, data=encode(draft), error="E_PUBLICATION_COLLISION")

        self.write(published["artifact_path"], {**result, "raw_coverage_gaps": []})
        self.invoke("prepare", digest, *args, error="E_CURRICULUM_BINDING")
        self.assertEqual(before, {path: (self.root / path).read_bytes() for path in prior})

    def test_only_exact_verified_approval_can_publish(self):
        fake_digest = "0" * 64
        self.invoke("publish-knowledge", fake_digest, error="E_IO")
        for disposition in ("disputed", "rejected", "correction_required"):
            with self.subTest(disposition=disposition):
                review = self.review(disposition)
                self.invoke("publish-knowledge", review["review_sha256"], error="E_APPROVED_REVIEW_REQUIRED")
                (self.root / review["review_path"]).unlink()
        review = self.review()
        self.invoke("publish-knowledge", fake_digest, error="E_REVIEW_DIGEST")
        forged = json.loads((self.root / review["review_path"]).read_bytes())
        forged["technical"]["evidence"][0]["span_sha256"] = fake_digest
        forged_digest = self.write(review["review_path"], forged)
        self.invoke("publish-knowledge", forged_digest, error="E_EVIDENCE_DIGEST")
        self.assertFalse((self.root / "artifacts/curriculum").exists())

    def test_curriculum_checks_authorization_draft_and_upstream_integrity(self):
        digest = self.review()["review_sha256"]

        def publish(_):
            return publication.publish_knowledge(self.root, self.request, digest, DATA_CLASS)

        with ThreadPoolExecutor(max_workers=2) as pool:
            validated, repeated = pool.map(publish, range(2))
        self.assertEqual(validated, repeated)
        authorization = self.authorize_curriculum(validated)

        def prepare(auth):
            return publication.prepare(self.root, self.request, digest, DATA_CLASS, auth)

        with self.assertRaisesRegex(Rejected, "E_VALIDATED_DIGEST"):
            prepare({**authorization, "validated_sha256": "0" * 64})
        with self.assertRaisesRegex(Rejected, "E_CURRICULUM_SCOPE"):
            prepare({**authorization, "scope": {**authorization["scope"], "constraints": ["Different scope"]}})
        request = prepare(authorization)
        draft = self.draft(request)
        sources = self.request["sources"]
        revised = deepcopy(authorization)
        revised["objectives"]["recognition"]["prerequisites"] = []
        with self.assertRaisesRegex(Rejected, "E_CURRICULUM_BINDING"):
            publication.project(prepare(revised), draft, sources)
        for objective in ("recognition", "outside"):
            wrong = deepcopy(draft)
            if objective in wrong["assessments"]:
                wrong["assessments"].pop(objective)
            else:
                wrong["assessments"][objective] = wrong["assessments"]["recognition"]
            with self.assertRaisesRegex(Rejected, "E_OBJECTIVE_SET"):
                publication.project(request, wrong, sources)

        draft["assessments"]["recognition"]["contribution"] = QUOTE
        with self.assertRaisesRegex(Rejected, "E_CURRICULUM_RETENTION"):
            publication.project(request, draft, sources)
        # Even a contribution to every authorized objective stays partial for the competency.
        draft["assessments"]["recognition"]["contribution"] = "Demonstrates transcription."
        draft["assessments"]["synthesis"]["contribution"] = "Synthetic stub for the coverage rule."
        self.assertEqual("partial", publication.project(request, draft, sources)["coverage"])
        for assessment in draft["assessments"].values():
            assessment["contribution"] = None
        self.assertEqual("uncovered", publication.project(request, draft, sources)["coverage"])

        path = validated["artifact_path"]
        record = json.loads((self.root / path).read_bytes())
        new_digest = self.write(path, {**record, "technical_evidence": []})
        with self.assertRaisesRegex(Rejected, "E_VALIDATED_BINDING"):
            prepare({**authorization, "validated_sha256": new_digest})
