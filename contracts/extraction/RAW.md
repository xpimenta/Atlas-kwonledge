# Raw Extraction Contract 0.2.0

A01 produces an immutable raw batch with candidates whose `validation_status` is `unvalidated`. A02 can inspect the evidence and evaluate source fidelity and technical correctness. [Wire schema](raw-extraction-0.2.0.schema.json)

## Authorized input and draft

The trusted caller supplies the authorized workspace, data class, independent Extraction Assignment 0.1.0 and original Research Contract assignments. This profile requires durable digest-bound captures for every selected v1.1.0 catalog occurrence and the `durable-reference-only` retention policy. The trusted caller confirms the authorized origin, redirects, processing and retention rights when preparing the capture. Data class is an authorization assertion by the trusted caller. The active profile admits authorized public or synthetic evidence under ADR-011.

`prepare` checks the assignment, catalog bytes and original assignments, then binds each capture to its catalog source, exact bytes and observed representation. It exposes a single complete bounded view of the selected captures. A partial capture retains its observed coverage. A missing, incompatible, ambiguous-policy or oversized input blocks the run. Ask the caller for a smaller set or capture if it exceeds the view budget. Publisher version pins are checked against comparable capture metadata. An entity-byte pin requires original entity bytes and cannot be established from the textual capture envelope.

The native A01 turn returns a `draft` with the prepared input digest, scoped candidates, coverage gaps and apparent contradiction pairs. Each candidate cites exact contiguous quotes from one source, indexed by `selection`. The helper resolves each quote once within that exact representation and rejects missing and ambiguous matches. It persists only locators and SHA-256 span digests. A short repeated quote can be resubmitted with distinguishing surrounding context if the excerpt bound allows it. The literal-copy guard on model-authored fields is heuristic. The evidence binding establishes where the quoted text occurs. A02 judges entailment, attribution, qualifiers and technical correctness.

## Candidate and batch

This candidate was produced from the synthetic rainfall fixture. The cited sentence occupies code-point offsets 0–72.

```json
{
  "candidate_id": "526a5d3e2f293fa73be194c4bb560ec5571ddfe69b64fd549bb33a37903bd9fd",
  "revision_id": "938e2797fd387be7b9817a6b228d741b354dc4c7ea7f9fe1854059f8ba50e182",
  "validation_status": "unvalidated",
  "selection": 0,
  "source_id": "sha256:a2983bc87d36f6ae1c628112397ffa49d1db94a63b76e4d822007f973066f0bb",
  "source_sha256": "224f90d18152c56ec98b2e6f7f79d4de4baf91a04039b6a4228f017f4b648f19",
  "kind": "claim",
  "language": "en",
  "text": "The guide uses millimeters to measure rainfall depth.",
  "qualifiers": [{"kind": "condition", "text": "Applies to staffed surveys."}],
  "limitations": ["Unstaffed surveys are outside the cited scope."],
  "uncertainty": null,
  "evidence": [{
    "locator": {"profile": "unicode-code-point-v1", "start": 0, "end": 72},
    "span_sha256": "a1268dabc9a300ec6083f2d50225bb25863a8252cf86307f0b566c65d636d289"
  }]
}
```

Source entries carry the selected catalog occurrence, capture path and capture-file digest, observed-text digest, origin, capture timestamp and tool, coverage, representation, transformation and version metadata. The locator is zero-based with an exclusive end in the exact Unicode text. SHA-256 covers the exact UTF-8 bytes at that span. Distinct from `source_sha256`, the capture-file digest covers the JSON envelope bytes and any catalog digest covers the catalog artifact bytes.

The candidate identity groups the same assignment ID, scoped source, kind, language and statement using the existing canonical identity encoding. Corrections to the statement create a new identity and should reference the superseded candidate in the review request. The revision binds the exact persisted candidate and prepared input, including qualifiers, limitations, uncertainty, source selection and evidence. Apparent contradiction pairs link two distinct candidate IDs in the same artifact with a reason. The batch digest binds the pair and both exact revisions. Source selections with zero candidates are recorded explicitly. With candidates, gaps, unrepresented selections or non-full captures produce `partial`. Other nonempty batches are `ready` for review. A zero-candidate batch is `empty` and records its gaps.

## Minimal handoff to A02

An authorized native request carries `contract_version`, `assignment_id`, `scope`, `artifact_path` and `artifact_sha256` from the receipt. The receipt also supplies the batch outcome and count. The artifact and capture files stay in their authorized workspace. A02 needs independent access to the authorized workspace, assignment, original research assignments and data class to run `verify` and inspect the underlying passages. A02 checks candidate evidence, then records fidelity and technical correctness separately against the artifact digest, candidate ID, revision ID and evidence before deciding what can be published. Delivery and completed review are separate observations. Use the artifact digest to reconcile a repeated request. The Knowledge Review Contract 0.1.0 specifies the single-candidate review separately.

Canonical JSON bytes are persisted with atomic no-replace publication and read-back at `artifacts/extraction/raw-0.2.0/assignment-<id>/<sha256>.json`. A replay of identical bytes reconciles against the same path. `verify` rechecks the digest, authorized inputs, evidence slices and the canonical projection from a fresh process. This supports local raw artifact recovery. Native delivery, fresh-session access and A02 replay require integration evidence.

The assignment 0.1.0 and the legacy extraction batch, operations, validators and datasets retain their existing formats. The active profile uses the assignment's applicable source, evidence, byte and candidate limits. Native turn cost, time and retry controls remain with the trusted operator and configured native runtime. The active source bundle excludes the historical semantic routes. Rebuild the historical bundle explicitly with `scripts/package-extract-knowledge.sh /absolute/path canonical 0.1.0`.
