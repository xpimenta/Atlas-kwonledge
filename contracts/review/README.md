# Knowledge Review Contract 0.1.0

A02 reviews one candidate from Raw Extraction Contract 0.2.0. The output is an immutable decision for that exact candidate and evidence. [Schema](knowledge-review-0.1.0.schema.json)

## Authorized inputs

The trusted caller provides A01's extraction assignment, its original research assignments, the authorized workspace, data class and a separate review authorization. The authorization contains the review contract version, raw artifact SHA-256, candidate ID, revision ID, reference date (`as_of`) and risk classification (`standard` or `additional-verification-required`). Select the risk classification before the native turn according to ADR-012. The handoff can supply identifiers. The trusted caller grants access and authorizes the target, date and risk classification independently of the model.

`prepare` reuses A01's catalog, capture, bounds and raw artifact checks. It recomputes the raw batch projection and all existing evidence bindings, then requires the exact candidate and revision. The native turn receives the verified candidate, cited passages and context, applicable gaps, any competing candidates linked to the target, and the same bounded authorized captures for technical evidence. Only authorized public or synthetic inputs are in scope. Additional evidence can be supplied through A01 in a newly authorized batch. The runtime must provide authorized processing and zero incremental expenditure.

## Decision and evidence

The draft echoes the exact prepared input digest. A02 records separately reasoned `fidelity` and `technical` judgments. Technical correctness includes explicit checks for currency, applicability, material qualifiers and contradictions. Each judgment or check can be `supported`, `unsupported` or `insufficient`. The overall rationales explain the statement and any material checks or omissions. Both judgments consider the statement under its stated restrictions and uncertainty.

`prepare` lists `assessment_targets` as JSON pointers into the verified review request. `field_assessments` must cover that list exactly, with one entry per structured qualifier, limitation, non-null uncertainty and apparent contradiction involving the target. Each entry supplies a fidelity status, a technical status, a rationale addressing both and the zero-based indexes of relevant quotes in `technical.evidence_quotes`. The persisted references keep the quote order so the same indexes address exact source spans in `technical.evidence`. An entry may omit evidence only when both statuses are `insufficient`.

An apparent contradiction is supported only when the rationale shows how the cited evidence reconciles it within the exact candidate's scope. An uncertainty is supported only when the evidence shows it is bounded or immaterial to the approved statement and this is explained. A confirmed material defect is `unsupported`. A material issue whose resolution is still uncertain is `insufficient`. The helper checks coverage, evidence bindings and the declared statuses. The native reviewer judges whether the evidence supports the rationale.

| Disposition | Deterministic gate and intended use |
|---|---|
| `approved` | Fidelity, technical correctness and every technical and field assessment are supported. At least one exact technical evidence passage is bound and no additional verification is required. |
| `correction_required` | At least one check is unsupported. Describe the demonstrated defect and the correction needed. |
| `disputed` | At least one judgment or check is insufficient, or additional verification is outstanding. Explain the conflict, evidence gap or unmet control. |
| `rejected` | At least one check is unsupported. Explain why the demonstrated defect makes the candidate unsuitable for the assigned scope. |

The record binds the input, raw artifact digest, candidate ID, revision ID, source identity, representation digest and original fidelity locators and span digests. A02 cites technical passages by zero-based source selection and exact quote. The helper resolves unique matches and stores the source identity, representation digest, Unicode locator and span digest. The two judgments may cite the same authoritative passage when it supports both assessments. The native reviewer evaluates the evidence and explains technical support independently from fidelity. Exact references establish traceability. Currency, applicability, evidentiary sufficiency and the distinction between correction and rejection remain semantic judgments. The literal-copy safeguard for rationale text is heuristic.

The initial profile blocks approval when the trusted authorization requires additional verification or the reviewer flags it as necessary. It records an applicable nonapproval disposition. A future integration must establish and bind the required independent or human verification before it can enable approval for those cases.

## Persistence and replay

Reviews use canonical JSON at `artifacts/review/knowledge-0.1.0/assignment-<id>/<input_sha256>.json`. Atomic no-replace publication verifies the stored bytes. Repeating the same payload produces the same receipt. A different result for the same input collides and must be reconciled. The same authorization on a fresh process recovers the existing verified review before another native turn. With a trusted review digest, `verify` checks the expected bytes. Without a prior receipt it reconstructs the record and recovers its digest from the authorized workspace. No review changes the A01 artifact.

The recipient checks the provided digest with the same authorized inputs. A change to the artifact, candidate revision or evidence requires fresh authorization and review. A change to the independently authorized reference date or risk also defines a new review request. A prior approval applies to its exact recorded subject and review context. Field assessment requirements were completed before the initial v0.1.0 publication. Drafts created during Action 066 without these assessments require a fresh review.

## Synthetic example

The raw rainfall candidate says millimeters apply to staffed surveys, adds a limitation excluding those surveys and expresses uncertainty about centimeters. The synthetic review records both material issues and keeps the decision disputed. The reference index points to the exact passage used in each assessment.

Review authorization

```json
{
  "contract_version": "0.1.0",
  "artifact_sha256": "6bbdb755b6721cf05c836eb524c3ffb032ba5cc1f8cbbe309eff583965614be5",
  "candidate_id": "526a5d3e2f293fa73be194c4bb560ec5571ddfe69b64fd549bb33a37903bd9fd",
  "revision_id": "ed6f439a46133d4549a4280bda447c341475148164b51d0c1ba1841c80acaf7e",
  "as_of": "2026-07-01",
  "risk": "standard"
}
```

Persisted review

```json
{
  "agent_id": "A02",
  "as_of": "2026-07-01",
  "assignment_id": "EXT-RAIN-001",
  "contract_version": "0.1.0",
  "decision_reason": "Resolve the reversed survey condition and unit.",
  "disposition": "disputed",
  "fidelity": {
    "rationale": "The candidate reverses the survey condition and introduces unit ambiguity.",
    "status": "unsupported"
  },
  "field_assessments": {
    "/candidate/limitations/0": {
      "evidence_indexes": [
        0
      ],
      "fidelity": "unsupported",
      "rationale": "The limit reverses the survey condition.",
      "technical": "unsupported"
    },
    "/candidate/qualifiers/0": {
      "evidence_indexes": [
        0
      ],
      "fidelity": "supported",
      "rationale": "The condition limits the measurement to staffed surveys.",
      "technical": "supported"
    },
    "/candidate/uncertainty": {
      "evidence_indexes": [
        0
      ],
      "fidelity": "unsupported",
      "rationale": "The guide fixes the unit, but the candidate leaves it unresolved.",
      "technical": "insufficient"
    }
  },
  "input_sha256": "57cd941817582706cd914913e21e62399fac5db6efd9e7972353f8ace2186e5f",
  "risk": "standard",
  "subject": {
    "artifact_path": "artifacts/extraction/raw-0.2.0/assignment-EXT-RAIN-001/6bbdb755b6721cf05c836eb524c3ffb032ba5cc1f8cbbe309eff583965614be5.json",
    "artifact_sha256": "6bbdb755b6721cf05c836eb524c3ffb032ba5cc1f8cbbe309eff583965614be5",
    "candidate_id": "526a5d3e2f293fa73be194c4bb560ec5571ddfe69b64fd549bb33a37903bd9fd",
    "evidence": [
      {
        "locator": {
          "end": 72,
          "profile": "unicode-code-point-v1",
          "start": 0
        },
        "span_sha256": "a1268dabc9a300ec6083f2d50225bb25863a8252cf86307f0b566c65d636d289"
      }
    ],
    "raw_contract_version": "0.2.0",
    "revision_id": "ed6f439a46133d4549a4280bda447c341475148164b51d0c1ba1841c80acaf7e",
    "source_id": "sha256:a2983bc87d36f6ae1c628112397ffa49d1db94a63b76e4d822007f973066f0bb",
    "source_sha256": "224f90d18152c56ec98b2e6f7f79d4de4baf91a04039b6a4228f017f4b648f19"
  },
  "technical": {
    "additional_verification_needed": false,
    "applicability": "supported",
    "contradictions": "unsupported",
    "currency": "supported",
    "evidence": [
      {
        "locator": {
          "end": 72,
          "profile": "unicode-code-point-v1",
          "start": 0
        },
        "selection": 0,
        "source_id": "sha256:a2983bc87d36f6ae1c628112397ffa49d1db94a63b76e4d822007f973066f0bb",
        "source_sha256": "224f90d18152c56ec98b2e6f7f79d4de4baf91a04039b6a4228f017f4b648f19",
        "span_sha256": "a1268dabc9a300ec6083f2d50225bb25863a8252cf86307f0b566c65d636d289"
      }
    ],
    "material_qualifiers": "unsupported",
    "rationale": "Millimeters are appropriate for depth. The competing unit and the survey exclusion need resolution.",
    "status": "supported"
  }
}
```
