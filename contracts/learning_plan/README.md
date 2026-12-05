# Initial learning plan 0.1.0

`plan.complete` consumes LearnerProfileUpdated 0.1.0, curriculum 0.2.0 and explicit
trusted budget. Independent standalone JSON Schema validates plan/draft/handoff.
The helper reuses A03 validation, A02 full provenance reconstruction, current identity
and public-reuse checks, bounded reads, immutable persist and read-back utilities.
No dependencies, provider calls, execution framework, scheduler or tutor are added.

Plan identity hashes exact source/curriculum/budget/status/binding. Recovery validates
stored data against those inputs and current provenance/authorization before returning.
JSON pointers prove existence and objective/reference membership, not semantic entailment.
Free text still needs native semantic judgment; schemas cannot prove truthful rationales,
complete gap disclosure, exclusion of disguised assessment answers or pedagogical quality.
The numeric experiment criterion is prospective, not observed evidence or a grade.
Expected/observed distinction is structural; observed_outcomes must remain empty.
The A05 projection includes only the teaching draft, never raw A06 keys or private rubric.
See the [native guide](../../agents/a04-learning-strategist/skills/plan-learning/EXECUTION.md).

Action 100 adds the independent [adaptive 0.2.0 contract](ADAPTIVE.md) and
`adaptive.complete`; initial 0.1.0 remains unchanged. New downstream execution is
explicitly blocked pending compatible A05/A06 interfaces.
