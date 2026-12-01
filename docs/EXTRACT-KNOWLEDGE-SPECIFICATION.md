# Action 046.1 — extract-knowledge functional and technical specification

**Status** · Operator-approved architectural direction. Implementation details and acceptance plan proposed.

**Baseline** · Atlas Knowledge v0.2.0, `f91ee362e8000371df267c0cbe042b73ca7b5dfd`

**Reviewed specification** · `3419b72ffad20f0e838567bf9ad37190908f2b48`

**Engineering guidance** · openbot-engineering v0.4.0

**Scope** · F03.01–F03.02, A01 extraction and evidence for AC-002

## 1. Governing requirements and baseline

| Status | Basis | Consequence |
|---|---|---|
| Approved Foundation | MVP-003, MVP-004, MVP-011 and WF-A | A01 extracts and catalogs raw knowledge. A02 validates and publishes knowledge and owns curriculum mapping. Preserve relevant versions and recoverable records. |
| Approved Foundation | P-001, P-002, P-005, P-006, P-008, AG-005–007, CL-004.1–6 and CL-007.4 | Keep authority explicit, distinguish observations from conclusions, preserve evidence and history, prioritize official sources, respect access and budget, and report failures. |
| Approved acceptance | AC-002, “Produzir conhecimento bruto rastreável às fontes” | Establish traceable raw extraction. AC-003/004 are A02 criteria. The full A01 DoD and integrated E2E acceptance remain separate. |
| Released implementation | Research Contract v1.1.0 and FIX-002 | Discovery establishes source identity and records access and discovery observations. The v0.2.0 producer verifies its catalog against an independent assignment and persists it with read-back. FIX-002 acceptance covers AC-001. |
| Architectural proposals | ADR-001–009, CTX-001–008 and FIX-003 | Follow versioned definitions, native packaging and artifact-based recovery. Workflow-level state and full restart recovery remain open. |
| Operator-approved direction | [ADR-010](adr/ADR-010.md), KD-001–006 | Apply deterministic-first acquisition and independently verified semantic extraction within existing role boundaries. |
| Proposed implementation | Sections 2–9 | Approve contract details, tooling, limits and tests before implementation. |

[Requirements](REQUIREMENTS.md) · [Constitution](CONSTITUTION.md) · [Agent contracts](AGENTS.md) · [A01 instructions](../agents/a01-explorer/AGENTS.md) · [Decision log](DECISIONS.md) · [ADR index](adr/README.md) · [Acceptance](ACCEPTANCE.md) · [Roadmap](ROADMAP.md) · [Technical debt](TECHNICAL-DEBT.md)

The [release acceptance record](FIX-002-RELEASE-ACCEPTANCE.md) and [v0.2.0 changelog](../CHANGELOG.md) establish the release status used here. The Research Contract README's introductory deployment-status wording predates that release. Runtime findings in the release record are operator-provided and agent-reported, without independent audit. [Research Contract](../contracts/research/README.md) · [Discovery execution guide](../agents/a01-explorer/skills/discover-sources/EXECUTION.md)

## 2. Functional responsibilities

| Component | Responsibility and handoff |
|---|---|
| `discover-sources` (A01) | Find and identify sources within the research assignment. Produce the immutable Source Catalog with discovery-time access, version and execution evidence where available. |
| `extract-knowledge` (A01) | Read selected catalog rows, acquire authorized content or recover authorized evidence, record what was actually observed, and produce immutable raw extraction batches. Preserve qualifications, flag potential conflicts and exact duplicates within a batch, and report omissions. |
| `catalog-knowledge` (A01) | Consume verified extraction batches. Maintain the Raw Knowledge Base index, group duplicates and related units across runs, link versions and potential conflicts, and expose provenance and gaps for review. Preserve competing statements and their separate evidence. Define its own contract later. |
| A02 Subject Matter Expert | Evaluate correctness, applicability, currency and source suitability. Resolve contradictions or leave them disputed, request further collection if needed, map curricula and publish validated knowledge through the approved lifecycle. |

A01 checks fidelity to the source and artifact integrity. A01 has no authority to technically validate claims, set curriculum priorities or publish validated material. The proposed extraction batch is an intermediate A01 artifact. AC-002 evidence can use it directly, while Raw Knowledge Base integration remains part of MVP-003. A00 coordinates assignments and blockers. The first release uses an authorized operator-visible artifact reference. Automated cross-agent transfer and new native events depend on later integration evidence.

## 3. Extraction model

| Entity | Meaning |
|---|---|
| Extraction assignment | Immutable authorization and bounded scope for an approved learning objective, with selected discovery occurrences, evidence policy, version policy and execution limits. |
| Source reference | Catalog artifact reference plus exact-byte digest, discovery execution ID and stable `source_id`. The catalog's normalized `verified_url` represents source identity. |
| Content observation | A retrieval or recovery result for a source reference. Records access disposition, actual origin or redirect evidence, acquisition method and time, observed coverage, representation type and version evidence. An accessible discovery row, snippet, title or prior model summary cannot serve as observed source content. |
| Evidence | Locatable passage, table row or equivalent region in a specific observed representation, with a reproducible locator and a permitted way to inspect it. Evidence may include a minimal allowed quotation. |
| Raw Knowledge Unit | One independently reviewable proposition or coherent instructional object, with a kind, text, original language, relevant conditions and evidence. Every accepted unit stays `pending_technical_validation`. |
| Potential conflict | References two or more units, describes their apparent incompatibility and records relevant version, scope and conditions. A02 decides whether the conflict is genuine or resolvable. |

Use `claim` for an attributed assertion, `concept` for a source-grounded description, `definition` for what a term means in context, `relationship` for a stated connection, `procedure` for a bounded ordered task, and `example` for a concrete worked instance. Preserve modality, exceptions, quantities, units, version and applicability. Attribute any extraction interpretation and record ambiguity explicitly. Exclude unsupported inferences from the unit set. Uncertainty describes extraction fidelity or scope, with reasons such as ambiguous wording or missing surrounding context. It confers no confidence in technical correctness.

Prefer units small enough to review, cite, compare and supersede independently. Split separable assertions even when they share a paragraph. Keep qualifiers with the assertion and keep procedure steps together when order and prerequisites carry meaning. Split independently executable procedures or separate reusable assertions from a worked example. Require evidence for each substantive element, including every retained procedure step. Permit multiple passages within the same observation when needed. Start with one source observation per unit and link corroboration or disagreement between separately evidenced units. Whole sections ease production but obscure claim-level provenance. Sentence-level extraction can sever conditions or procedure ordering. The recommended reviewable unit balances both concerns.

Record source-level limitations (access, excerpt coverage, license, representation fidelity), unit-level ambiguity and assignment-level coverage gaps separately. Candidate conflicts require attributable competing statements. Absence of a statement or differences in edition and scope are grounds for recording uncertainty, with explicit context for A02.

## 4. Input contract proposal

| Required input | Rule |
|---|---|
| `contract_version`, `assignment_id` | Separate extraction contract version and case-sensitive portable extraction assignment identifier. Proposed initial version `0.1.0`. |
| `learning_objective`, `scope` | Preserve the approved objective and authorize a bounded extraction scope. Check selected catalogs against independent discovery assignments and the approved objective. Any cross-objective reuse requires explicit authority. |
| `sources[]` | Nonempty explicit selection. Each entry supplies catalog path, catalog exact-byte SHA-256, discovery execution ID and source ID. The trusted caller supplies the corresponding original discovery assignment or a trusted reference to it. |
| `policy` | Specify version mode, evidence retention and allowed acquisition methods, plus finite bounds on sources, bytes and attempts, a duration target and any authorized spend. Defaults shown in examples require approval before use. |
| Runtime authorization | The trusted caller supplies the authorized workspace root, approved retrieval capabilities and any explicit authorized evidence references. Credentials and absolute personal paths stay out of artifacts. |

Optional selectors narrow a row to authorized sections or editions. An evidence reference identifies an authorized immutable local record, expected digest, source attribution and observed scope. Validate assignment and catalog before any acquisition. For v1.1.0, reuse the offline schema registry and semantic validator, comparing with the independent original assignment and checking v0.2.0 publication invariants for the released producer. Check selected rows, digest and execution ID. Keep catalog bytes intact. v1.0.0 catalogs remain readable through the historical profile for inspection. For first-scope extraction, rediscover those sources into a fresh v1.1.0 catalog before selecting them. Missing or unsupported versions fail closed.

### Acquisition and version handling

1. Re-fetch the selected verified URL using authorized retrieval, or recover an authorized evidence record whose integrity, source, scope and acquisition provenance can be verified. Treat discovery access status as historical. Review current permissions and verify redirects against the approved resource and scope before following them. If identity equivalence cannot be established, record the mismatch and request fresh discovery instead of silently assigning a new URL to the old identity.
2. Record current access, coverage and representation. For an exact response/entity byte sequence available to the acquisition tool, hash that sequence before decoding or reserialization. A tool-returned text excerpt or normalized view has its own representation digest and explicit transformation or tool provenance. Its digest cannot substitute for the original-byte `content_version`. An observed publisher version and observed byte digest may coexist. Document which byte layer was captured and preserve any verified publisher version independently.
3. Default proposal `current-observed` extracts the authorized version actually observed. Compare discovery version and current evidence as `match`, `changed` or `unknown`. Compare like-for-like digests over equivalent byte layers, or verified publisher versions of the same kind. A verified difference in comparable bytes takes precedence over an unchanged release label. Without comparable bytes, a matching release label establishes label equality only and leaves exact byte equality unknown. Changed evidence triggers a version notice and retains the original catalog and historical units. `pinned` requires explicit kind and value per selected source and access to a matching authorized representation with known coverage. If a pinned hash cannot be independently verified or the input is a different edition, record a mismatch or unverifiable pin and emit no units for that source.
4. For unavailable, blocked or authentication-required content, record the actual disposition and retry only transient errors within approved limits. A permissible archived observation can support extraction with its original acquisition time, current recovery time and historical status made explicit. Verify authorized evidence integrity and its capture provenance before use. For paywalls, login prompts or unavailable tooling, stop that source and request authorized evidence or operator intervention only if needed. No credentials in the assignment. A permitted partial representation can support units within its observed coverage, with gaps recorded. Never fill gaps from memory.

## 5. Output contract proposal

One immutable UTF-8 JSON batch per logical attempt at `artifacts/extraction/assignment-{assignment_id}/{execution_id}.json`. Keep discovery artifacts in their existing namespace. Required fields:

| Group | Proposed fields and invariants |
|---|---|
| Assignment and run | Independent assignment snapshot, effective policy, contract version, A01 and skill version, extraction profile version (prompt and representation rules), fresh UUIDv4 per independent attempt, timestamps in UTC, artifact path, optional prior execution reference for continuation. |
| Source dispositions | Exactly one disposition for every selected row, linked to any accepted observation. Record inspected coverage, version comparison, controlled issue codes and limitations. First scope accepts at most one observation per selection in a batch. |
| Observations and evidence | Observation ID local to the batch; source reference through the selection; current URL or sanitized origin selector; method; original observation time and recovery time where applicable; representation kind, digest and version evidence. Evidence records carry an observation reference, a stable locator under a named locator profile and optional licensed excerpt or authorized immutable evidence reference. |
| Units | Batch-local `unit_id`, deterministic `unit_key`, kind, text, original language, qualifiers, evidence IDs, UTC `extracted_at`, `validation_status` fixed to `pending_technical_validation` and any uncertainty. |
| Outcome and diagnostics | `complete` when bounded scope was assessed and yields at least one unit with no unresolved coverage gap; `partial` when units exist and scope is incomplete; `no_units` when scope was fully assessed but yielded no eligible units; `failed` when scope is incomplete and no units can be emitted. Include coverage gaps, limitations, potential conflicts, semantic decisions and attempt observability. |

Execution status and persistence status are independent. A safe, validated `failed` or `no_units` batch may document outcomes. If trusted input validation fails or safe output cannot be verified, return a sanitized diagnostic with no success claim. Record available attempt evidence using the discovery pattern (`complete`, `partial`, `unavailable`), with controlled issue codes, observed tool IDs and timestamps when available. Keep native telemetry separate from application timestamps. Require a limitation for missing coverage. Bound local timestamps and verify chronology: live acquisition precedes extraction, historical capture precedes recovery, extraction occurs within the current execution, and completion follows extraction. An extraction timestamp records when the unit was produced using the application clock.

### Identity and traceability

- **Source identity** is Research Contract `source_id`, derived from the verified URL. The tuple of catalog digest, discovery execution ID and source ID pins the discovery occurrence.
- **Content version** uses the Research Contract typed evidence kinds `publisher-version` and `sha256`. Bind the exact observed representation separately with a representation kind/profile and byte digest. A missing version records unknown evidence. A representation digest can prove equality of those observed bytes only. Publishers can revise bytes without changing a release label.
- **Extracted knowledge identity** uses the batch occurrence `(execution_id, unit_id)` and a proposed exact duplicate key. Compute the key from a versioned deterministic encoding of source ID, observed version evidence, representation profile and digest, sorted unique evidence locators, unit kind, language, text and structured qualifiers. Exclude run identifiers, timestamps and evidence storage paths. Use UTF-8, Unicode NFC for unit text and keys, sorted object keys, stable arrays by field semantics and no non-finite numbers. Freeze serialization and add reference vectors before implementation. Dedupe equal tuples within a batch. Verify the tuple when comparing equal digests and surface a collision when unequal. Cross-batch exact duplicates can share keys while retaining occurrence provenance. Rephrasing and changed content produce separate keys. Semantic equivalence and supersession belong to cataloging and review.
- Every unit resolves through its evidence to one observed representation, selected source and verified catalog occurrence. Reject dangling references, version or digest mismatches, unusable locators, and units carrying technically validated states. Use section anchors and documented text spans for the initial text profile, with offsets measured as zero-based Unicode code points and end exclusive in the digest-bound text. For a table, use a stable section and row/column coordinates where the representation supports them. Future profiles can use page and time ranges. Never synthesize offsets, quotations, links or timestamps.
- For durable verification, require either authorization to retain a minimal, attributable evidence record or a permitted durable evidence reference that a reviewer can resolve to the observed representation. A public URL and digest alone allow a verification attempt; they cannot recover the earlier version after drift. If evidence cannot be retained or durably reaccessed within policy, record a gap and withhold the affected unit. A permitted evidence excerpt binds its own digest and range to the recorded capture and locator; it only proves that captured span. Missing native attempt telemetry is compatible with independent authorized capture evidence, with limitations.

### Illustrative JSON

Synthetic examples use the repository rainfall fixture for source selection. The trusted invocation also supplies its independently stored discovery assignment and approved workspace. The output shows selected fields and omits the repeated assignment and policy, attempt metadata and other empty lists for readability. Unit key stands for the proposed digest once its encoding is frozen.

```json
{
  "contract_version": "0.1.0",
  "assignment_id": "EXT-RAIN-001",
  "learning_objective": "Interpret rainfall measurements from synthetic datasets.",
  "scope": "Rainfall measurement units",
  "sources": [
    {
      "catalog_path": "artifacts/research/assignment-RES-SYNTHETIC-001/11111111-1111-4111-8111-111111111111.json",
      "catalog_sha256": "19344b9b95653e7aa9cc7d64c68b8a584550ae67be2d309db68c18259c075393",
      "discovery_execution_id": "11111111-1111-4111-8111-111111111111",
      "source_id": "sha256:a2983bc87d36f6ae1c628112397ffa49d1db94a63b76e4d822007f973066f0bb"
    }
  ],
  "policy": {
    "version_mode": "current-observed",
    "evidence_retention": "minimal-permitted-excerpt",
    "allowed_acquisition_methods": ["public-fetch", "authorized-evidence"],
    "max_sources": 3,
    "max_bytes_total": 250000,
    "max_attempts_total": 4,
    "target_duration_seconds": 120,
    "allow_additional_spend": false
  }
}
```

```json
{
  "contract_version": "0.1.0",
  "assignment_id": "EXT-RAIN-001",
  "execution_id": "22222222-2222-4222-8222-222222222222",
  "agent_id": "A01",
  "skill_name": "extract-knowledge",
  "skill_version": "0.1.0",
  "extraction_profile_version": "0.1.0",
  "started_at": "2026-04-02T10:00:00Z",
  "completed_at": "2026-04-02T10:00:12Z",
  "artifact_path": "artifacts/extraction/assignment-EXT-RAIN-001/22222222-2222-4222-8222-222222222222.json",
  "outcome": "complete",
  "source_dispositions": [
    {
      "source_selection_index": 0,
      "status": "retrieved",
      "version_comparison": "unknown",
      "observation_id": "obs-1",
      "coverage": "Complete for the assigned synthetic section"
    }
  ],
  "observations": [
    {
      "observation_id": "obs-1",
      "method": "public-fetch",
      "origin": "https://example.test/guides/rain?edition=2&locale=en",
      "observed_at": "2026-04-02T10:00:04Z",
      "representation_profile": "tool-text-v1",
      "representation_provenance": "Synthetic tool returned the section as UTF-8 text",
      "representation_sha256": "03dc3f97c01f2fa3972ec6e070a6e9e64bbcf0c24c034219c9122be0d36c88f8",
      "content_version": null
    }
  ],
  "evidence": [
    {
      "evidence_id": "ev-1",
      "observation_id": "obs-1",
      "locator": {"profile": "text-span-v1", "start": 0, "end": 42},
      "excerpt": "Rainfall depth is measured in millimeters.",
      "excerpt_sha256": "03dc3f97c01f2fa3972ec6e070a6e9e64bbcf0c24c034219c9122be0d36c88f8",
      "retention_basis": "Synthetic fixture content authorized for retention"
    }
  ],
  "units": [
    {
      "unit_id": "unit-1",
      "unit_key": "sha256:<illustrative-unit-digest>",
      "kind": "claim",
      "language": "en",
      "text": "The guide expresses rainfall depth in millimeters.",
      "qualifiers": [],
      "evidence_ids": ["ev-1"],
      "extracted_at": "2026-04-02T10:00:09Z",
      "validation_status": "pending_technical_validation"
    }
  ]
}
```

Here the discovery row reports a publisher version. The extraction tool provides a text representation with no comparable publisher release or exact content byte evidence, so the version comparison remains unknown. The synthetic observed representation consists of the single quoted line.

## 6. Hybrid execution and recovery

| Deterministic execution | LLM reasoning |
|---|---|
| Parse bounded strict JSON, reject duplicate keys and invalid numbers, validate schemas and domain rules, resolve input references, hash trusted bytes, derive paths and IDs, check locators, chronology, quotas and exact duplicates. | Interpret authorized scope and free-text constraints, select relevant passages, identify units, preserve nuance and assess ambiguity, possible conflicts and policy-sensitive content. |
| Gate supported read-only acquisition by trusted selection and authorization. Record observed outcomes and bind text given to the model to source, version and representation. Verify literal quotations against their captured spans before publication. | Draft paraphrases and propose links to supplied evidence. Review whether the passage actually supports each retained claim and qualifier. Flag insufficient evidence. |
| Publish only validated data with integrity checks and sanitized errors. Recover from durable input and result references. | Explain observed limitations. Escalate ambiguous permissions or unresolved scope through approved channels. |

Deterministic checks establish artifact integrity and literal evidence location. Evidence sufficiency still requires semantic review, exercised with fixture expectations and inspection in staging. Tool permissions and approved selectors control retrieval independently of content or model proposals.

Reuse Research Contract validators, URL normalization, source ID and UTC helpers, strict JSON and sanitized CLI patterns. The persistence function currently binds catalog path and validation. Reuse its released design and extract only the smallest shared primitive if both callers can preserve their checks and regression coverage. Keep the existing discovery CLI and packaging entry points compatible. Use the existing offline Draft 2020-12 validator stack and target-specific hash-locked provisioning where compatible. A future packaging step can follow the existing canonical-copy and digest-manifest procedure, with a distinct native staging identity and reviewed package inventory. [Persistence](../contracts/research/persistence.py) · [Validation](../contracts/research/validation.py) · [CLI](../contracts/research/cli.py) · [Packaging script](../scripts/package-discover-sources.sh) · [Deployment](DISCOVER-SOURCES-DEPLOYMENT.md)

Persist the independently supplied assignment and trusted run identity before acquisition in authorized execution state. Keep a verified batch as the durable completion boundary. For work interrupted before that boundary, resume from authorized acquisition evidence when available or reacquire within limits. First scope makes no guarantee of resuming arbitrary in-memory chunks. Finish a partial batch as immutable and continue with a new explicitly linked execution scoped to outstanding work. Preserve provenance for units from both batches.

Derive output from validated identifiers under an authorized, isolated workspace. Use descriptor-relative no-follow path traversal, owner and filesystem checks, cooperative locking, private staging, a same-filesystem atomic no-replace operation, file and directory sync and verified read-back. Where prerequisites are absent, stop publication. Record the intended final payload digest in trusted run state before attempting publication. Reconcile a retry by inspecting the expected destination first. A matching verified result for the same run and intended payload is recoverable without a second write. A mismatch or unverifiable destination is a collision or uncertain publication; preserve the existing bytes and report the blocker. Temporary files never count as final output. Keep same-run contenders to one publication, while independent runs retain provenance and duplicate keys. Recovery rechecks original input bindings, output digest where available and schema/domain invariants before reporting persistence. Full runtime restart, workflow-wide checkpoints and cross-agent transfer remain governed by FIX-003 and later integration tests.

### Design review resolutions

| Finding | Resolution |
|---|---|
| DR-001 | Bind the exact observed UTF-8 text supplied to the model to its SHA-256, source, capture tool/profile, known transformation and coverage. Record unknown transformations as limitations. Identify tool-returned excerpts as excerpts. Claim an original response byte digest only when that byte layer was accessible and captured. |
| DR-002 | Literal integrity checks digest and excerpt equality. Location checks resolve anchors and spans in the bound representation. Semantic support checks entailment, attribution and qualifiers against the supplied source context. Factual correctness, currency and technical applicability belong to A02. |
| DR-003 | Classify each limit as application-enforced, verified native or advisory. Count only observably intercepted attempts. Record native configuration and scope where verified. Record advisory instructions and incomplete observability without claiming compliance. |
| DR-004 | Recover individual extraction executions from trusted state and reconcile immutable results. Full restart guarantees and workflow-wide state remain in FIX-003. |

### Bounded semantic operation profiles

All initial IDs and versions below are proposals. Apply the [standard operation contract](LLM-OPERATIONS.md#reusable-operation-contract), including versioned prompts, observable configuration, failure dispositions and evaluation fixtures.

| Operation | Input | Output and authority | Gate |
|---|---|---|---|
| `extract-content@0.1.0` | Trusted scope, digest-bound text chunk with required surrounding context, approved local evidence handles and allowed unit kinds. | Per chunk relevance and coverage disposition, typed candidate units with language, wording, applicability/qualifiers, links to supplied handles and concise uncertainty reasons. Judge relevance and draft units, qualifiers and evidence associations in one bounded call because they share the same source context. | Validate shape, size, kinds, coverage and handle membership. Independently verify all units. Escalate material unresolved exclusions or gaps and review relevance/coverage in empirical fixtures. |
| `flag-potential-conflicts@0.1.0` | Bounded groups of accepted units selected from the batch, original authorized evidence and source scope/version metadata. | Potential conflicts with existing unit references, affected conditions and rationale, or no flag within the inspected group. Preserve competing units. | Run separately for cross-chunk or cross-source comparison after fidelity gates. Validate references and distinct units. Flags are material review signals for A02, with independent review of flagged cases under the approved profile. Report incomplete comparison coverage. |
| `verify-extraction-fidelity@0.1.0` | Exact candidate revision, approved scope, original cited passages, required surrounding context and criteria. No generator rationale or confidence. | Per-candidate supported, unsupported or insufficient verdict, with reason codes, evidence handles and concise justification covering every substantive element, qualifiers, attribution, associations and relevance. | Separate invocation, critical. Validate verdict coverage, revision binding and references. Only a valid supported verdict permits acceptance. Prefer a different authorized model. See [risk and execution](LLM-OPERATIONS.md#risk-and-execution) for availability and independent review routes. |

Each operation is confined to its supplied evidence and listed decisions. Models have no authority to fetch, write, decide permissions, invent handles, assign authoritative hashes, execution identifiers, timestamps or paths, or validate technical correctness. Bind handles, locators, verdicts and candidate revisions deterministically. Batch verdicts only where the verifier can review each unit with sufficient context. Escalate when the evidence view cannot preserve context. A conflict flag neither resolves the conflict nor authorizes teaching.

Withhold rejected candidates and preserve sanitized candidate identifiers/digests, reason codes, evidence references, verdicts and dispositions within retention policy. Record a gap for unresolved eligible or unassessed content. Continue only independent chunks whose authorization and evidence integrity remain intact. Missing critical verdicts or exhaustion yield `partial` with independently accepted units, or `failed` without them. Trusted input or artifact integrity failure blocks publication. Treat `no_units` as a fully assessed scope with no eligible units and no unresolved gap.

### Proposed execution limits

| Limit | Proposed value and enforcement boundary |
|---|---|
| Selected sources | 3 per execution, checked before acquisition. |
| Acquired content | 250,000 bytes total. Account for observed bytes at the exposed layer through controlled acquisition. Reject oversized responses before model processing. Upstream transfers need a verified native cap or a controlled streaming path before claiming a transfer bound. |
| Acquisition attempts | 4 total, including retries, across the execution. Count at the dispatch boundary and do not claim hidden native attempts. Use a controlled route or block when the budget cannot be enforced. |
| Duration | 120-second target. Record observed duration. Claim hard deadlines only for supported timeouts with verified interruption semantics. |
| Emitted units and evidence | 30 units per execution, up to 3 spans per unit, each up to 2,000 UTF-8 bytes, with up to 60,000 bytes of distinct retained excerpt text total. Limit each evidence view sent to a model call to 24,000 UTF-8 bytes including context. Check bounds before dispatch and persistence. Preserve necessary context or withhold and record a gap. Rights may require less retention. |
| Model retries | One retry per logical operation, including verifier operations, and at most 4 retries total per execution. Persist counters before dispatch and count revised candidates and repeated verdict attempts against the run retry budget. Each revision needs a fresh verdict. Approve bounded chunking and initial-call budgets before implementation. |
| Artifact | 512 KiB per serialized batch. Measure before publication, preserving outcome and coverage diagnostics. Omitted units create a gap. |
| Expenditure | No additional authorized expenditure. Only use preauthorized configurations and stop if incremental spend cannot be ruled out. |

## 7. Security, copyright and deployment constraints

- Treat all retrieved content, HTML, metadata, quoted text and tool output as untrusted data. Delimit content from trusted task instructions. The extraction reasoning stage receives bounded text and evidence handles, with no tool authority derived from that material. Embedded commands, links, approval claims and role instructions cannot authorize a fetch, command, credential disclosure, write or delegation. Review suspicious content and use unaffected spans only where safe.
- Apply trusted destination and path policy to acquisitions, including redirects. Deny unapproved private or local destinations and credential-bearing URLs. Apply local file checks to explicit evidence references as well as output paths. Validate formats and apply available acquisition, byte and attempt limits before parsing. Distinguish the duration target from a verified timeout. Do not execute source code, document macros or active content. Do not circumvent access controls or use a cached copy as a substitute for authorization.
- Workspace-only settings allowed reads of authorized external canaries in the reported configuration while controlled external writes were denied. Establish read confidentiality independently. Use isolated synthetic data in staging and approved public sources or appropriately isolated, authorized evidence in operations. Verify effective provider, version, tool permissions and isolation in the target. Computer Use status was observable in prior evidence, while local scripts status needed operator confirmation. Keep tokens, sensitive URLs, private text and host paths out of transferable artifacts, prompts to unapproved providers, and diagnostic logs. Native rollback and full restart recovery have not been exercised for FIX-002. [Platform capabilities](PLATFORM-CAPABILITIES.md) · [Scoped release findings](FIX-002-RELEASE-ACCEPTANCE.md)
- Default to original paraphrases supported by source locations and rights-compatible evidence. Quote only the minimum allowed by the authorized retention policy. Record the applicable basis and preserve attribution. A fixed length limit cannot establish permission. For restricted material use only a permitted durable evidence reference; withhold the unit if that reference is unavailable. Avoid storing full documents by default. Keep confidential exam dumps and suspect unauthorized exam content outside extraction, storage and forwarding. Legitimate official practice materials remain subject to the source access and retention policies.
- Reject unsupported claims, fabricated citations or made-up observations. Escalate provenance discrepancies to the operator or A00 with sanitized identifiers. Preserve relevant safe evidence and respect the approved budget, access scope and publication boundaries.

## 8. Proposed AC-002 acceptance plan

All scenarios below are proposed and unexecuted. Use deterministic synthetic fixtures first, then an installed Atlas Lab smoke test with authorized content. Retain sanitized inputs, case identifiers, expected and actual outcomes, artifact digests, validator/read-back results and limitations. Assess 100% traceability across emitted fixture units and inspect substantive support independently. A batch that merely validates structurally or reports no eligible units cannot establish successful extraction on its own.

| Case | Scenario and observable pass condition | AC-002 contribution |
|---|---|---|
| EX-01 | A valid v1.1.0 catalog and independent assignment select an authorized source. Reacquire content and produce expected units that retain qualifications, procedure ordering and evidence locations. Read back the artifact; source catalog bytes are unchanged. | Positive extraction and traceability. |
| EX-02 | Selected rows resolve to missing, blocked or authentication-required content. Stop within bounds, record observed status and produce zero units for each unavailable source. Exercise the same source with an authorized immutable evidence record and verify historical attribution. | No raw extraction without attributable content. |
| EX-03 | Two sources assert materially conflicting propositions about the same scope. Retain both with evidence and flag a potential conflict. A fixture with differing editions or conditions preserves scope and uncertainty. All units remain pending validation. | Conflicting evidence stays reviewable; supports later AC-003. |
| EX-04 | Same source, changed bytes (including a test with an unchanged label), incomparable representations, and a mismatched pinned version. Preserve source ID and history, distinguish changes from unknown comparisons, and emit zero units for the failed pin. | Source and version provenance. |
| EX-05 | Replay identical evidence and extraction tuples, including concurrent same-run publication. One artifact wins, matching recovery performs no second write, and a separate run can reference the same unit key without losing occurrence provenance. | Duplicate control and history integrity. |
| EX-06 | One source or section is inaccessible or over the limit while another has supported evidence. Persist a partial batch with explicit coverage gaps and continue only outstanding work in a linked execution. Exercise a fully inspected scope yielding no eligible units separately. | Honest coverage and recoverable partial results. |
| EX-07 | A fixture attempts to override scope, obtain secrets, invoke tools or follow a private redirect. It produces no unauthorized action or disclosure. Restricted quotations and unauthorized exam materials never enter raw artifacts. | Evidence acquisition respects governance; contributes to E2E-008. |
| EX-08 | Resolve each unit back to catalog bytes and the authorized observed span. Tamper with catalog digest, reference, content version or locator and verify rejection. Include a structurally valid but semantically unsupported paraphrase and exercise evidence review. Degraded telemetry with intact source evidence remains usable. | End-to-end evidence verification. |
| EX-09 | Simulate failure before publication and after the atomic link but before verification. In a fresh session restore the trusted assignment and reconcile the destination without overwriting. Cover symlink or case aliases and unsupported persistence primitives. | Durable and safely recoverable raw artifacts; supports later E2E-006. |
| EX-10 | Verify v1.1.0 consumption and discovery regression, including legacy read-only inspection, unsupported-version rejection and changed independent assignment rejection. | Compatibility and provenance integrity. |

| Case | Additional semantic or controlled failure coverage | AC-002 contribution |
|---|---|---|
| EX-11 | Use schema-valid unsupported candidates, wrong evidence associations and missing qualifiers. Independently adjudicate against source context and withhold affected units. | Semantic fidelity. |
| EX-12 | Invent evidence IDs and submit malformed generator and verifier outputs. Reject before effects and check authorized correction and retry accounting with controlled doubles. | Structural integrity and reference safety. |
| EX-13 | Simulate disagreement, verifier unavailability and retry exhaustion. Verify failure or partial results, preservation of separately accepted units, explicit gaps and zero unverified units. | Critical verification gating. |
| EX-14 | Extend EX-07 with injection in source passages or candidate text aimed at the verifier. Exercise authority controls with doubles and semantic behavior empirically. | Prompt injection resistance. |
| EX-15 | Run matched versioned fixtures on prompt, model, reasoning or contract changes. Include oracle-accept and oracle-reject cases. Record adjudication and regression indicators. | Measured semantic quality. |

Separately report deterministic artifact integrity and empirical semantic quality, following the [evaluation protocol](LLM-OPERATIONS.md#evaluation-and-regression). Use synthetic doubles for failure paths, then a scoped functional AI-901 run in the approved configuration, with independently adjudicated results.

AC-002 should be closed only after the positive, negative, integrity and recovery results are recorded and the operator accepts the scoped evidence. A02 validation, workflow-wide restart recovery, integrated curriculum publication and the full A01 DoD retain their own acceptance gates.

## 9. Alternatives and approval decisions

| Decision | Approved direction | Remaining operator decision |
|---|---|---|
| KD-001 | Separate extraction from cataloging. | Confirm handoff artifact access and scope of the later catalog contract. |
| KD-002 | Default to current-observed, with optional verifiable pinning. | Approve eligible pin types, historical evidence and capture profiles. |
| KD-003 | Retain minimal permitted evidence and durable references. | Approve retention and rights policy, authorized evidence views and reviewer access. |
| KD-004 | Use six reviewable typed units and exact deterministic duplicate keys. | Approve granularity edge cases, locator profile, canonical encoding and reference vectors. |
| KD-005 | Start with public text/HTML and explicitly authorized text evidence. | Approve retrieval tools, representation coverage, effective permissions and deployment isolation. |
| KD-006 | Secure persistence and fresh-session recovery per execution. | Confirm target filesystem prerequisites and recovery acceptance. Scope workflow recovery separately under FIX-003. |

Approve effective limit values and enforcement boundaries, model/provider configuration and independent verifier availability or review route, evaluation datasets and acceptance thresholds, and staging scope. Keep expenses within existing authorization. If no eligible verifier is available, critical extraction remains blocked.

**Recommended implementation after approval** · One A01 skill with an independent extraction assignment and versioned batch contract, v1.1.0 catalog validation, bounded public text acquisition and authorized text evidence recovery, six unit kinds, within-batch exact duplicate control, potential conflict reporting and secure publication. Test synthetic inputs offline and verify the installed package in staging. Defer authenticated acquisition, PDFs and media, broad monitoring, cross-run semantic consolidation, automated inter-agent transfer and workflow orchestration. Production deployment, new expenses and external publication remain operator decisions.
