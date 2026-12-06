# Adaptive learning plan 0.2.0 — Action 100

`adaptive.complete` consumes an authenticated LearnerProfileUpdated 0.2.0, exact
previous LearningPlanUpdated 0.1.0, original longitudinal verification inputs and
explicit caller authorization. The independent JSON Schema is
`learning-plan-0.2.0.schema.json`. Historical contracts remain unchanged.

The caller authenticates principal, descriptors and authority (including allowed
strategy decisions, intervention permission and minutes). Registry grants are
checked separately for current context.read, learner.process, artifact.persist
and knowledge.reuse. An authorization ID alone is not proof of consent.
The existing A03 verifier recovers the full chain without analysis, including A02
provenance, A06 scope, A05 incomplete intervention and exact predecessor. No keys
are opened. The native callback receives a copy of verified evidence and authority
and returns only adaptation. Invalid output fails without a semantic retry.

Decisions: maintain, adjust, replace or defer. Null intervention is valid for any
decision and mandatory for defer. Strategy elements cite previous draft pointers;
maintain/defer preserve elements, adjust/replace identify a change. Priorities and
activities remain within verified covered curriculum and competency scope. An
intervention must have positive durations summing to its bounded authorized time.
Rationale/support pointer resolution is deterministic; relevance, construct
alignment and pedagogical quality remain semantic responsibilities of A04.

The old experiment is copied unchanged as unevaluable with success null. Scores
3/6 and 6/6 never determine its outcome. Incomplete exposure, inconclusive
hypotheses and comparability uncertainty remain in exact upstream evidence.
The prospective experiment is a new proposal, never a retrospective correction.
It specifies construct, objective, inclusion/exclusion rules, numerator, fixed
denominator, threshold, operator, missing-response policy and unevaluable cases.
No observed outcomes or claimed frozen membership can be supplied by planning.

## Versioned downstream boundary

LearningPlanUpdated 0.2.0 carries only exact plan/predecessor references and an
explicit execution block. A05 0.1.0 accepts only the historical plan. A06 0.3.0
has no implemented prospective metric membership protocol. Neither is silently
adapted. This action changes neither implementation and dispatches nothing.

Before future responses, a separately authorized A06 integration must establish
and immutably publish the exact assessment reference/digest and nonempty unique
(item_id, criterion_id) membership, verify objective/construct against rubric,
and freeze membership before any response. An ambiguous criterion, missing
freeze, empty denominator, invalid/missing grade, changed assessment/rubric or
construct mismatch makes the experiment unevaluable. Missing learner responses
count as not met in the fixed denominator; missing grades are unevaluable.
A06 independently creates items and grades using frozen rubric and current
responses only. Never send the full adaptive plan, hypothesis, expected outcomes,
threshold or comparison rule into native grading. A future separate authorized
consumer may compare independent grades against the frozen metric. No comparison,
freezer, assessment generation, grading or generic experiment engine is added here.

Publication is content-addressed by exact inputs/authority and immutable. Recovery
rechecks current permissions and upstream inputs before returning the same handoff;
no callback runs for a durable artifact. Lost acknowledgement after durable write
recovers; failure before persistence needs manual reconciliation and cannot promise
exactly-once semantic execution. Repeated 0.2.0→0.2.0 adaptation is unsupported.

Action 106 adds a separate opt-in [A06 0.4.0 integration](../assessment/PROSPECTIVE.md)
for explicit assessment authorization and pre-response membership. Statements above
about A06 0.3.0 remain historical and valid; the existing A04 handoff flag is
preserved. Defer grants no new assessment or intervention authority. No A05 adaptive
execution or A03 prospective evaluation is implemented.

Action 118 adds a separate opt-in [continuous 0.3.0](../../docs/A118-CONTINUOUS-ADAPTIVE-PLANNING.md)
with prospective profile 0.4.0, exact adaptive predecessors and A03 custody.
The historical 0.2.0 restrictions above remain unchanged.
