# A05 continuous tutoring

1. A04 recovers the published 0.3.0 handoff and calls
   `learning_plan.execution_custody.issue` for A05. Send the exact receipt and
   allowlisted attachments by native messages in bounded batches. Reconcile
   delivery and verify each digest in the authorized A05 workspace. Resolve
   trusted sender, recipient and root identities from native/operator state.
2. Instantiate `tutoring.continuous.Session` with that receiver, the explicit
   execution grant and a resolver for its current value. Deferred/null plans
   stop here. Persist the initial checkpoint and serialize effects per session.
3. Recover the exact checkpoint and call `prepare` for one native semantic turn.
   Retain the original packet digest and response. For every learner-facing
   exposure kind, use `prepare_output(checkpoint, response, timing, a00_session_id)`
   before delivery. This durable preparation validates semantics structurally,
   without publishing exposure or a waiting checkpoint. Recover its deterministic
   `.prepared.json` reference with `recover_output` after a restart; never generate
   a new question because delivery or finalization failed.
4. A00 verifies the prepared output and original task input digest, authorizes
   `prepare_message`, checks current grants/budget and dispatches. Only an actual
   authenticated delivered receipt permits `finalize_tutor_delivery`, which calls
   A05 `finalize_output` with the real ID and verifies the resulting checkpoint.
   A participation request now waits; explanation/example/feedback/adaptation
   returns to active. Unknown sends require reconciliation without automatic retry.
   Early external responses remain durably buffered in A00 until this exact waiting
   checkpoint is verified. `learner_turn` reads only the external resolver.
   Synthetic participants require explicit independent authorization. Non-visible
   activity/completion markers still use `tutor_turn`; historical APIs remain
   available for callers that already supply actual delivery evidence.
5. On process loss, reopen using the exact checkpoint. Record an explicit
   interruption with its reason and measured totals or null for unknowns.
   Under a current grant and measured cumulative totals, `resume` appends an
   operator checkpoint and restores any outstanding wait. Earlier interruption
   reports remain exact records of their own revision.
   Distinguish elapsed, active teaching and waiting totals. Record remaining
   elapsed time as unclassified and do not infer missing intervals. Check the
   authorized elapsed limit before learner-facing effects. The helper validates
   recorded boundaries and does not run a timer or enforce automatic expiry.
6. Publish `report` for terminal evidence in A05. Keep its exact plan,
   observed exposure, transcript, curriculum assessments, uncompleted activities
   and observations. Share only explicitly authorized evidence with the next
   custodian. Separate A06 authorization is required and its semantic turns
   must not receive the tutor transcript.
