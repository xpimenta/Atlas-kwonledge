# Targeted prospective assessment 0.5.0 — Action 109

Opt-in, new assignments only. Historical contracts/results 0.1.0–0.4.0 are immutable
and retain their original semantics. Identity remains 0.1.0; A02 curriculum remains
0.2.0; the adaptive plan stays 0.2.0; prospective membership stays 0.1.0.

The assignment and independent trusted scope authorization require
`purpose=targeted-evidence`. A06 chooses 1–6 items, each with 1–4 independently
creditable binary criteria, with no dimension quotas. Dimensions are recall,
understanding, application, analysis, evaluation and creation. These bounds cap this
experimental short instrument; they are neither pedagogical requirements nor a
reason to reduce size to obtain a successful execution. Unsupported purpose/size
or insufficient evidence stops without questions, membership, responses or score.

The frozen keyset includes `design={rationale, evidence_sufficient:true,
criteria_independent:true}`. Rationale explains alignment of purpose, authorized
objective, evidence, count and dimensions and missing coverage. Native A06 checks
semantic entailment, criterion independence within/across items and sufficiency.
Attestations and exact excerpts do not deterministically prove those judgments.
The existing deterministic validators check structure, IDs, objective contribution,
exact supporting-unit excerpts, authorization, digests and immutable publication.

Every criterion is worth one point. Item possible = count of its frozen criteria;
item earned = sum of met judgments. Missing items earn zero and retain their full
possible points. Total possible = sum of item possible (1–24); total earned = sum
of item earned; percentage = round(100 * earned / possible, 2), using the existing
Python rounding convention. There are no weights, fractions or model-supplied scores.
There is no global competency classification. Result/evidence carry targeted purpose;
coverage remains partial, mastery insufficient-evidence and retention not-assessed.
`reasoning=targeted-item-observations-only` bounds cognitive observations to these
items; it does not establish a separate comprehensive reasoning measure.

All [prospective controls](PROSPECTIVE.md) apply to 0.5.0: exact independently
verified original A04 plan, separate permission, exhaustive independent selection,
nonempty immutable membership before any responses (even empty), and lineage checks
at submission. The original metric is copied exactly, including its pending planning
membership declaration, threshold, construct, rules and missing-response policy.
The receipt records actual frozen members and denominator; no metric normalization,
threshold recalibration, plan rewrite or A03 outcome evaluation is introduced.
Total assessment percentage and the metric's selected-criterion fraction are distinct.

A targeted instrument may produce valid bounded observations while remaining
inadequate for a particular metric: ambiguous/empty selection still stops. Never
change questions, membership or instrument size to cross a threshold. A reduced
count alone cannot cure the Action 108 evidence stop; A06 must establish sufficiency
for the authorized claim afresh. Historical adaptive consumer restrictions remain.

Generation, selection and grading use separate native stage packets; operational
and historical examples stay outside their contexts. Functional independence is an
instructional boundary; runtime confidentiality is still unverified. Trusted caller,
serialized assignment operations and existing filesystem integrity assumptions remain.
No infrastructure, generic assessment engine or automatic semantic retries are added.
[Concise native procedure](../../agents/a06-independent-assessor/skills/diagnose-competency/TARGETED-EXECUTION.md).
