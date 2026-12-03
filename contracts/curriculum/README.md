# Validated Knowledge and Curriculum Map 0.1.0

A02 publishes one approved unit per exact review and maps one unit to authorized objectives for one AI-901 competency. The trusted caller supplies the authorized extraction assignment, original research assignments, workspace, data class, review authorization and exact review SHA-256. A digest identifies bytes. Authorization and A02 authorship rely on the trusted caller and workspace boundary already established by the review contract. [Review contract](../review/README.md) · [Native execution](../../agents/a02-subject-matter-expert/skills/build-curriculum/EXECUTION.md)

## Validated Knowledge 0.1.0

`publish-knowledge` reconstructs and verifies A01's raw batch and A02's stored decision, including the decision's subject, candidate revision and source passages. Publication requires an exact digest match and an `approved` disposition. The helper projects the authorized data class and scope, original candidate, raw coverage gaps, fidelity evidence, technical evidence and immutable review reference into the record. The original candidate retains its raw status in the snapshot. Its approval is represented by the bound A02 review. [Schema](validated-knowledge-0.1.0.schema.json)

The file lives at `artifacts/curriculum/validated-knowledge-0.1.0/assignment-<id>/<review_sha256>.json`. A changed candidate revision, raw artifact, review date or risk requires the matching review and authorization. This profile preserves a historical approval for its exact context. Selection of the currently authorized review, later supersession and revocation remain caller responsibilities.

## Curriculum Map 0.1.0

The trusted caller authorizes the map independently of the model. The authorization pins the published unit's digest, repeats its exact extraction scope, and supplies one competency with the official guide URL, its skills effective date, a section, and up to 12 scoped objectives. Objective keys are stable within the authorization. Each objective carries its statement and any known prerequisites. The caller verifies the official guide revision and relevance of the selected objectives before authorizing. The helper checks the shape, exact scope and digest offline. [Schema](curriculum-map-0.1.0.schema.json)

`prepare` verifies the unit against its upstream chain and binds the full authorization and unit to `input_sha256`. The native OpenBot turn receives the projected unit and authorization. The model returns one assessment per authorized objective, with a specific `contribution` or `null`, and a mandatory `gap`. Each contribution refers to the single validated record bound by `validated_path` and `authorization.validated_sha256`. The helper retains the original objectives, prerequisites and extraction gaps and derives competency coverage as `partial` if any objective has a contribution, or `uncovered` otherwise. There is no complete state in this profile. Relevance, adequacy of the contribution and completeness of the stated gaps remain semantic judgments. The literal-copy safeguard is heuristic.

The file lives at `artifacts/curriculum/curriculum-map-0.1.0/assignment-<id>/<input_sha256>.json`. Both output types use canonical JSON and atomic no-replace publication with read-back. The CLI receipt includes `contract_version`, `artifact_path` and `artifact_sha256`. Identical retries return the same receipt. Different bytes at the same path trigger a collision or verification failure. `prepare` reconstructs and recovers a verified existing map before a new semantic turn. Invalid or unavailable upstream evidence blocks prepare even for an existing map. A new authorization has a distinct input digest.

## Offline example

The example uses a synthetic recording-transcription candidate, one simulated approved review and the speech slice of **Identify AI workloads** in the AI-901 guide. It uses paraphrased objectives and local prerequisite labels. The fixture generates a matching upstream chain in a temporary workspace. [Test fixture and replay](../../tests/curriculum/test_publication.py) · [Microsoft Learn study guide](https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-901#identify-ai-workloads)

Example curriculum authorization

```json
{
  "contract_version": "0.1.0",
  "validated_sha256": "4c52780d3e8951eba2bc6787296f5b9437c034e298f87f89c03790f06943afec",
  "scope": {
    "learning_objective": "Identify capabilities of speech recognition and speech synthesis.",
    "scope": "AI-901 / Identify AI workloads / speech capabilities",
    "constraints": []
  },
  "competency": {
    "exam": "AI-901",
    "guide_url": "https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-901",
    "effective_date": "2026-04-15",
    "section": "Identify AI workloads"
  },
  "objectives": {
    "recognition": {
      "statement": "Identify features of speech recognition.",
      "prerequisites": ["Distinguish spoken audio from written text."]
    },
    "synthesis": {
      "statement": "Identify features of speech synthesis.",
      "prerequisites": []
    }
  }
}
```

Example native draft. The persisted map computes `coverage: "partial"` and carries the raw gap about the missing synthesis example.

```json
{
  "contract_version": "0.1.0",
  "input_sha256": "361acf672bf52fae1a18227534357d21a837def484092562c4e9bdc43961c6fc",
  "assessments": {
    "recognition": {
      "contribution": "Illustrates transcription from a recording.",
      "gap": "Live input and recognition features beyond transcription remain unaddressed."
    },
    "synthesis": {
      "contribution": null,
      "gap": "Speech synthesis requires a separate validated example."
    }
  }
}
```
