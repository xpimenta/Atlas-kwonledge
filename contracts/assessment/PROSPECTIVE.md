# A06 prospective assessment — Action 106

Assessment 0.4.0 retains the 0.3.0 item/rubric, authorization, publication and
scoring contracts. Its mandatory `prospective` field names an exact adaptive plan
and separate assessment authorization ID; the trusted scope authorization must
contain the identical field. A defer plan never grants assessment or intervention
authority. Historical 0.1.0–0.3.0 paths remain unchanged. No native run is claimed.

`Diagnostic(..., prospective_verification={previous, verification})` receives the
original A04 predecessor handoff and original verification bundle. The existing
`adaptive.complete` verifier reconstructs the full authorized lineage, with a
callback that always rejects semantic execution. A missing published plan fails.
It checks exact learner/goal, curriculum, plan digest and current grants. This
profile does not execute A05 or change A03. Existing adaptive handoff's historical
execution-blocked flag is preserved; only explicitly authorized 0.4.0 assessments
can use this new path.

`freeze_membership(select)` calls native A06 once to classify **every** frozen
rubric criterion. The callback receives only the frozen keyset and objective,
construct, inclusion and exclusion rules. Each decision carries item_id,
criterion_id, included, unambiguous=true, construct_matches=true and rationale.
For excluded criteria, construct_matches means that A06 has checked alignment of
the classification with the target construct, not that the criterion is included.
Ambiguity or unsupported construct alignment must stop rather than invent a true
attestation. No lexical matcher substitutes for semantic judgment.

The independent `prospective-membership-0.1.0.schema.json` validates membership and
receipt. Deterministic checks require an exhaustive, unique decision set, exact
objective for included criteria and nonempty canonical membership. The record
binds the exact assignment, assessment, keyset/rubric, plan, learner, goal, objective,
construct and entire metric policy. Its immutable receipt exposes references and
fixed denominator without keys, hypothesis, threshold or grades. A future separately
authorized A03 consumer must read and verify the referenced membership and result,
check every included grade and apply the preserved metric. No outcome evaluator
is implemented in this Action.

`submit` for 0.4.0 rechecks the membership and full lineage before persistence.
No membership can first be published if any response artifact exists, even empty.
The check repeats after selection. Callers must serialize operations per assignment;
there is no new transactional storage service, adversarial filesystem protection
or cross-process exactly-once semantic guarantee. Filesystem integrity and trusted
caller provenance remain existing trust boundaries. Direct writes outside these
helpers cannot establish prospective chronology; imported artifacts require trusted
procedural provenance. A06 must not receive answers in its selection context.

Grading remains `judge(frozen_keyset, current_responses)` and `grade-input` returns
only those objects and their digests. Plan, metric, selection decisions, hypotheses,
thresholds, expected outcomes and previous grades never enter the grading packet.
Use a fresh native grading context; packets alone cannot establish runtime secrecy.

Missing answers count as not met in the fixed denominator. Missing/invalid grading,
missing/late membership, ambiguity, empty denominator, changed assessment/rubric,
or objective/construct mismatch make experiment evaluation unavailable. Do not
replace the original unevaluable experiment or infer effectiveness from totals.
Durable membership recovers without another selection callback, including after
lost acknowledgement. Failure before durable write requires manual reconciliation;
never automatically retry semantic selection. Immutable publication uses existing
publication helpers, without artifact transport or shared storage infrastructure.

A future A03 verifier can compare the receipt's exact membership digest to its
record, then compare the record's binding, assessment and rubric references to the
published 0.4.0 result's binding, assessment and keyset references. It needs no
answer-key contents to count the listed criterion judgments. The receipt alone is
not a result or authorization, and omitted or invalid judgments must never be
silently converted into successful criteria. No such consumer is added here.

`metric.membership` retains the exact original plan's pending declaration for
provenance. The new membership record's verified `members` and receipt establish
the freeze; the copied planning declaration is not the assessment lifecycle state.

Action 109 extends this same prospective path to opt-in [assessment 0.5.0](TARGETED.md).
The 0.4.0 schema, historical artifacts and membership 0.1.0 contract remain unchanged.
