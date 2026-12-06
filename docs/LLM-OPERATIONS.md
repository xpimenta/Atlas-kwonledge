# LLM operation contracts and verification

[ADR-012](adr/ADR-012.md) updates [ADR-010](adr/ADR-010.md) for native OpenBot execution. Use the bounded contracts, deterministic checks and empirical evaluation principles below. In the active extraction profile, A01 persists explicitly unvalidated raw candidates and A02 reviews source fidelity and technical correctness before publication. Apply independent verification beyond that role boundary when required by risk. The per-invocation dispatch, verifier receipts and evaluation bindings below describe the deferred v0.1.0 implementation. The [Action 060 acceptance plan](EXTRACT-KNOWLEDGE-ACCEPTANCE.md#action-060--aceitação-do-perfil-nativo) governs adaptation of the procedure and preserves the historical fixtures and thresholds.

## Reusable operation contract

| Field | Required specification |
|---|---|
| Identity and responsibility | Operation ID and contract version, owning role, bounded semantic question and intended use. Version the prompt independently. |
| Input and authorized evidence | Required fields, scope, permitted views, coverage, provenance and trusted evidence handles. Distinguish instructions from untrusted evidence. |
| Output | Typed fields, cardinalities, permitted verdicts, evidence references, uncertainty and concise justification. |
| Decision authority | Enumerate permitted choices and forbidden actions, including scope expansion, new evidence acquisition, tool invocation and authoritative state changes where unauthorized. |
| Deterministic validation | Check authorization, shape, reference membership, identity and scope bindings, field bounds and domain invariants before effects. |
| Risk and verification | Classify consequences and reversibility. Specify independence, evidence, verdict criteria, coverage and acceptance gates. |
| Failure and retries | Define dispositions, escalation, retryable failures, exact attempt budgets and exhaustion behavior. |
| Evaluation fixtures | Version evidence, oracle annotations, expected properties, acceptable and prohibited outputs, failure cases and verification expectations. |
| Configuration and execution evidence | Record observable model, reasoning configuration and tool/profile versions, input and candidate references or digests, decisions, verdicts, concise reasons, disposition, attempts and available timing/cost. Report missing telemetry explicitly. |

Preserve permitted evidence and sanitized records. Private model reasoning and generator confidence are unnecessary for verification.

## Risk and execution

| Risk | Proposed verification policy |
|---|---|
| Low | Deterministic gating for reversible, low-consequence suggestions. Use annotated sampling to monitor semantic drift. |
| Material | Define independent review coverage in the contract before running, with mandatory review for flagged cases and a deterministic sample if authorized. Escalate unresolved material cases. |
| Critical | Verify each affected decision before its effect. Use independent verification when required by the consequence and reversibility assessment. Trusted policy owns authorization. In the active extraction profile, A02 verifies source fidelity and technical correctness before publication. |

Validate trusted inputs deterministically. Generate a bounded candidate, then validate structure, limits and evidence bindings. Where required, dispatch an independent verification request on the original authorized evidence and exact revision. Bind its execution, invocation, scope, constraints, criteria version and evidence context. Require the response to echo that binding. Persist controlled decisions, reasons and references and verify their projections on publication and recovery. Humans can review original evidence through an explicitly approved independent review route with equivalent recorded criteria.

A different reasoning level on one model can add review while preserving shared model failure modes. Agreement is evidence of agreement only. Consult the [platform register](PLATFORM-CAPABILITIES.md) for reported tooling and telemetry. Native multi-model routing and operational verifier isolation remain unverified for this design. Approve an available configuration or review route before relying on it. Critical work stays blocked where a required verifier is unavailable. Use existing authorized access and expenditure limits.

| Failure | Disposition |
|---|---|
| Malformed generator output or invented handle | Reject before semantic review. Permit a bounded correction with validation findings when authorized. Never repair a handle by guessing. |
| Unsupported claim, insufficient evidence, wrong association or missing qualifier | Withhold affected candidates. Retry only when an authorized revision can address the defect with supplied evidence. Record gaps where evidence is insufficient. |
| Generator and verifier disagree | Withhold, record the verdict and reasons, then permit a bounded revision or escalate for independent review. Require a fresh verdict for changed candidates. |
| Invalid verifier output | Treat as absent after deterministic validation. Retry only within the configured budget. |
| Verifier unavailable or retry exhausted | Withhold candidates requiring the missing verdict. Record blocked or failed disposition and any independently accepted subset. Escalate when necessary. |
| Untrusted instructions | Keep authority in trusted policy. Block unauthorized actions and record affected coverage. |

## Evaluation and regression

Deterministic software tests exercise parsing, evidence membership and locators, state transitions, limits, retries, persistence and recovery with controlled model doubles. Empirical evaluation runs actual configured operations against versioned annotated cases and measures semantic behavior separately. Maintain authorized evidence snapshots or durable versioned references, known inputs, expected semantic properties, alternative acceptable outputs, prohibited outputs, failure cases and expected verifier decisions. Use held-out cases where possible and independent human adjudication against the evidence and rubric. Include known supported and defective candidates in verifier fixtures so both error rates are measurable.

| Indicator | Numerator / denominator or method |
|---|---|
| Unsupported claim rate | Unsupported substantive assertions / all adjudicated emitted assertions. |
| Evidence fidelity | Links with correct context and semantic support / the frozen required links for positive cases plus additional links claimed by accepted units. Missing required links remain in the denominator. |
| Qualifier preservation | Required qualifier instances faithfully retained / frozen qualifier instances across all positive cases. |
| Fabricated reference rate | Candidate reference occurrences absent from the trusted evidence inventory / all candidate reference occurrences before deterministic filtering. |
| Verifier false acceptance rate | Oracle-reject candidates accepted / all oracle-reject candidates presented for verification. |
| Verifier false rejection rate | Oracle-accept candidates with a valid `unsupported` verdict / all frozen oracle-accept candidates. Report unsupported, insufficient, missing, blocked and invalid separately. Promotion review requires a conclusive verdict for every positive case. |
| Semantic task completion rate | Tasks with validated execution evidence and matching adjudicated rubric / all registered dataset tasks. A registration or inconclusive positive verdict contributes zero completed tasks. |
| Retry frequency | Operation invocations with at least one retry / all logical operation invocations. Also report total attempts. |
| Cost and latency | For observable runs report measured total cost and cost per measured run, elapsed median and tail latency, sample size and telemetry coverage. Separate component and end-to-end measurements. |

Record dataset, oracle and configuration versions, reviewed stage, sample sizes, numerators, denominators, missing values and limitations. A zero denominator is unmeasured. Compare matched cases and review regressions in critical and adversarial strata separately. Repeat runs where feasible to expose variance. Approve rubrics, sample sizes and promotion thresholds before applying them. Re-evaluate on prompt, model, reasoning configuration or semantic contract changes. Unmeasured quality and model confidence provide no basis for a correctness claim.

The extraction pilot pins the canonical dataset digest and regenerates operation inputs for each run and case. Validate operation receipts against the configured route, invocation and exact request and response bytes. Attach a digest-bound case artifact and human adjudication to the same receipt set. Score deterministic software evidence from per-test reports whose implementation digest, suite digest and full test inventory match the expected suites. The harness checks consistency of submitted records. The independent reviewer must confirm their provenance, actual execution, and the independence of the configured verifier and adjudicator. [Action 050 pilot evidence format](EXTRACT-KNOWLEDGE-ACCEPTANCE.md#action-050--formato-de-evidência-do-piloto-020)

## Standing subscription policy — Action 106

Normal use of existing registered subscription accounts is authorized. Independent
billing telemetry and repeated financial confirmation are not prerequisites for
subscription-covered operations. Record available observability and missing fields
without converting them into a financial approval gate. Additional purchases,
paid API credits and separately billed services require explicit authorization.
Historical reports retain their original cost statements and limitations. Native
execution, artifact access and publication permissions remain separately scoped.
