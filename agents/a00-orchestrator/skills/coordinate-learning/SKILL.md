---
name: coordinate-learning
description: Coordinate one authorized synthetic A06 to A03 to A04 handoff with native messages and durable operational checkpoints.
metadata:
  version: "0.1.0"
---

1. Resolve the authorized laboratory identities, current principal/registry and
   trusted latest checkpoint. Do not infer identity from display names or channels.
2. Verify exact AssessmentCompleted 0.3.0 using coordinator.start; initial A06
   generation/coverage and authorization remain A06 responsibilities.
3. Record dependencies, missing permissions, blockers and specialist dispositions.
   Never erase them to make a task eligible. Ambiguous authority stops execution.
4. Obtain current operator authorization for the exact assignment, binding, target
   and input descriptor digest. coordinator.change(authorize) checks that scope.
5. Call eligible to prepare a bounded packet; include the durable assignment and
   latest checkpoint reference. Persist change(prepare) BEFORE native dispatch.
   This consumes a hop and marks delivery uncertain even if the session stops.
6. Only in a separately authorized experiment, use supported native messaging to
   the confirmed persistent role. Verify target version/tool availability first.
   No fallback provider adapter or shell messaging. No onward delegation.
7. Record observed delivery separately. On interruption restore; query the recipient
   for this assignment, inspect exact artifacts and reconcile before any repetition.
   This helper deliberately offers no retry/reset-to-unsent operation.
8. On exact specialist completion, change(complete) recovers existing publication
   with a callback that fails if semantic work would be needed. A03 output permits
   a separately authorized A04 handoff; A04 output ends this bounded experiment.
9. Persist/read back each event before the next effect. Duplicate event ID with
   identical bytes is a no-op; conflicting bytes stop. Keep operator interventions
   and reasons in history. New evidence cannot silently revise old decisions.
10. For an existing adaptive result use observe_adaptive with exact original
    verification/authority. It recovers only, blocks downstream and proposes no cycle.

See EXECUTION.md and contracts/orchestration/README.md. No live execution is
implied by preparing a packet or by offline tests.

For the opt-in A04 0.3.0 conversational cycle, use
[CONVERSATIONAL-EXECUTION.md](CONVERSATIONAL-EXECUTION.md) and
`contracts.orchestration.conversation.Conversation`. The operator and trusted
native adapter own registry revisions, authenticated events and native effects.
The historical procedure above remains available for AssessmentCompleted 0.3.0.
