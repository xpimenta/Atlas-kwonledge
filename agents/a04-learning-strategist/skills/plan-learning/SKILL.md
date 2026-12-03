---
name: plan-learning
description: Produce an initial evidence-bound learning plan and one provisional experiment from an authorized learner profile, verified partial curriculum and explicit time budget.
metadata:
  version: "0.1.0"
---

Follow ../../AGENTS.md and EXECUTION.md. In exactly one native semantic turn return
only the draft defined by contracts/learning_plan/learning-plan-0.1.0.schema.json.
Prioritize objective IDs already supported by curriculum assessments. Every objective
rationale, method choice, hypothesis and remaining-gap entry cites both exact profile
analysis and curriculum assessment JSON pointers. Objective rationale cites its exact
/assessments/<escaped-objective-id> entry. References resolve structurally; judge their
semantic relevance yourself. Prefer application/understanding gaps over rehearsing
recall only when the actual evidence supports that choice. Never hard-code this order.

Select a provisional method, explain why it could address the observed gap and state
uncertainty. Plan one session within the authorized minutes; positive activity durations
sum exactly to the session duration. Each activity cites exact authorized knowledge
receipts supporting its covered objective. Do not extend coverage via free-text labels,
examples or instructions. If needed content is absent, record it as an explicit gap.
Preserve upstream coverage gaps, contradictions, limitations and unknown preferences,
retention and method effectiveness in remaining_gaps. Do not turn a hypothesis into fact.

Define exactly one bounded experiment: provisional hypothesis, expected observations,
observations that would support/challenge it, numeric threshold with metric and unit,
and empty observed_outcomes. Require A06 to independently design novel follow-up tasks
restricted to covered knowledge, with item-level evidence and a measure aligned with
the threshold. Include timing relative to the session and comparable evidence needed;
follow-up is a requirement, not a scheduled or authorized extra session. One comparison
cannot establish causal effectiveness, retention or mastery. Include no independent
questions, rubrics, answer keys or assessment content in the plan or A05 context.
