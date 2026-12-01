# LLM operation contracts and verification

[ADR-010](adr/ADR-010.md) establishes the approved direction. This guide specifies the design pattern and evaluation method. The first implementation and pilot fixtures are recorded under [Action 047](EXTRACT-KNOWLEDGE-ACCEPTANCE.md).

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
| Critical | Every affected candidate requires independent verification and deterministic acceptance gating. Examples include an extraction accepted as source-supported or a semantic decision on authorization or consequential scope. Trusted policy owns authorization. |

Validate trusted inputs deterministically. Generate a bounded candidate, then validate structure, limits and evidence bindings. Where required, run an independent verifier on the original authorized evidence and candidate, bound to that candidate revision. Provide the task criteria and relevant context without generator reasoning, confidence or prior verdict. Validate the returned verdict, decide acceptance, rejection or escalation in deterministic code, and persist the permitted record deterministically. Humans can review original evidence through an explicitly approved independent review route with equivalent recorded criteria.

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
| Evidence fidelity | Adjudicated claim-to-evidence links with correct context and semantic support / all adjudicated claimed links. |
| Qualifier preservation | Required qualifier instances faithfully retained / required instances for the adjudicated attempted units. Count missing units separately in completion. |
| Fabricated reference rate | Candidate reference occurrences absent from the trusted evidence inventory / all candidate reference occurrences before deterministic filtering. |
| Verifier false acceptance rate | Oracle-reject candidates accepted / all oracle-reject candidates presented for verification. |
| Verifier false rejection rate | Oracle-accept candidates rejected / all oracle-accept candidates presented. Report invalid, inconclusive and unavailable verdicts separately for both oracle groups. |
| Semantic task completion rate | Eligible evaluated tasks meeting the full rubric, including required dispositions / all eligible evaluated tasks. Report blocked and partial cases by reason. |
| Retry frequency | Operation invocations with at least one retry / all logical operation invocations. Also report total attempts. |
| Cost and latency | For observable runs report measured total cost and cost per measured run, elapsed median and tail latency, sample size and telemetry coverage. Separate component and end-to-end measurements. |

Record dataset, oracle and configuration versions, reviewed stage, sample sizes, numerators, denominators, missing values and limitations. A zero denominator is unmeasured. Compare matched cases and review regressions in critical and adversarial strata separately. Repeat runs where feasible to expose variance. Approve rubrics, sample sizes and promotion thresholds before applying them. Re-evaluate on prompt, model, reasoning configuration or semantic contract changes. Unmeasured quality and model confidence provide no basis for a correctness claim.
