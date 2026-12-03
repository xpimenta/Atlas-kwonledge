# Prepared native execution guide — no execution authorized

A separately authorized Atlas Lab run must first verify supported agent/skill registration,
discoverability and package hashes. Resolve the real Action 091 LearningPlanUpdated 0.1.0
receipt from trusted task state, exact curriculum receipt, original A02 authorization and
review inputs, current principal/registry and explicit human execution/time authorization.
Do not substitute repository fixtures or inspect independent assessment keys.

Use the existing environment with jsonschema; no SDK, engine, scheduler or dependency added:

```python
from contracts.tutoring.session import Session
runner = Session(root, current_registry, principal, learning_plan_descriptor,
                 curriculum_reference, a02_authorization, original_a02_inputs,
                 execution_authorization)
checkpoint = runner.start()
record = runner.recover(checkpoint)
# Native conversation produces one actual interaction at a time.
checkpoint = runner.advance(checkpoint, actual_turn)
handoff = runner.report(checkpoint, remaining_gaps, experiment_observations)
```

execution_authorization: authorization_id, session_id (1–80 letters/digits/_/-),
binding (identity 0.1.0), plan (exact plan receipt), execute=true, minutes (positive integer). It must authorize
this exact plan/session; identifiers are trusted task references, not signatures.
Use a distinct authorization/session ID for a separately authorized new session.
The helper requires planned session minutes <= authorized minutes <= A04 budget.

actual_turn fields: activity (zero-based A04 activity index), kind (schema enum), text
(actual utterance/response or explicit completion/interruption reason), knowledge (exact
activity receipts), observations (text, observed/inference, prior basis_turns indexes),
elapsed_seconds (cumulative observed active session seconds), time_source (actual trusted
measurement origin). Start the trusted timer before teaching; carry the accumulated total
across recovery and exclude pauses only if actually measured. Unknown duration is null
and permits only interruption. Never derive duration from planned minutes. No autonomous
clock or timer enforcement is claimed; measure again before/after each bounded native turn.
Budget reached: terminal turn only; exceeded: interruption records actual overrun.

Persist each checkpoint receipt in trusted assignment state before the next conversation
turn. Recover the latest numbered artifact through context.read if acknowledgement is
ambiguous; immutable next revision rejects divergent replay. For identical submitted turns,
advance may be repeated safely. Do not replay an utterance already recorded. A native
utterance delivered before persistence has ambiguous delivery: reconcile with the learner,
record uncertainty and interrupt if necessary; exactly-once conversation is not guaranteed.
Recovery validates the full prefix and upstream authority; terminal sessions cannot resume.
Interrupted work remains incomplete. Any new execution needs separate authorization.

Explicit activity_completed follows actual participation, then completion closes all
activities. interruption can close any partial activity. A terminal report embeds the
complete checkpoint, exact plan/context and authorized knowledge references, including
all actual turns, observed difficulties, feedback and adaptations. Report summaries cannot
change on retry: reuse identical lists after ambiguous publication acknowledgement.
LearningSessionCompleted 0.1.0 includes report receipt, binding and terminal status for
A03/A06; interrupted status does not mean all activities completed. Consumers must verify
receipt, current ownership/authority and report schema; no automatic downstream action.

For the proposed 15-minute synthetic plan: follow its worked examples, guided explanations
and category-selection practice exactly as the immutable descriptor specifies. Do not
teach uncovered generation capabilities. Keep the >=75% criterion for subsequent independent
A06 assessment; guided practice supplies no independent score or effectiveness conclusion.
All AC remain OPEN, explicitly AC-009 and AC-010. Record native evidence separately.
