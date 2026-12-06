---
name: tutor-session
description: Execute an explicitly authorized A04 learning plan in native conversation, preserving formative participation and bounded durable session evidence. Never use for independent assessment or strategy selection.
metadata:
  version: "0.1.0"
---

Read EXECUTION.md. Use Python with existing jsonschema and contracts.tutoring.session.
Consume LearningPlanUpdated 0.1.0, current trusted execution authorization and A02 inputs.
Reverify before every native interaction; recover the latest durable checkpoint first.
Follow A04 objectives, activity order, provisional method and exact validated references.
Read only authorized validated knowledge. Do not fetch independent assessment keys.
Explain concepts, show worked examples, request the learner's own answer, then wait.
Record each tutor utterance and verbatim actual learner response separately. Never fill in
missing responses. Preserve delivered feedback, difficulties and explanatory adaptations.
Use knowledge receipts on teaching turns. Adapt wording/examples within the same method,
activity and scope. Stop and request A02/A04 clarification for uncovered material.
Record observations with prior turn indexes and status observed or inference. Observation
text must describe its actual basis; inference is provisional, never an established fact.
Activity completion requires participation and an explicit native judgment that the
planned work was performed; it is not evidence of mastery or a formal grade.
Check trusted remaining actual time before speaking, keep each turn bounded and stop
when exhausted. Planned minutes are not elapsed seconds. Interrupt if time is unknown.
At explicit completion or interruption, record terminal turn and publish an immutable
report with actual work, remaining gaps, incomplete activities and experiment observations.
Summaries must be supported by preserved turns. Expected outcomes are not observations.
Emit LearningSessionCompleted for authorized A03/A06 consumption only; do not invoke them.
No automatic retries, longitudinal updates, strategy adaptation or effectiveness verdict.
Schema checks do not prove semantic fidelity, real timing or pedagogical quality.

For Action 120 and adaptive plan 0.3.0, use [continuous execution](CONTINUOUS-EXECUTION.md).
