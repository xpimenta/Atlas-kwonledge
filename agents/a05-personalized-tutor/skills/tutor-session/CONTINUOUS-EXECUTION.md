# A05 continuous tutoring

1. A04 recovers the published 0.3.0 handoff and calls
   `learning_plan.execution_custody.issue` for A05. Send the exact receipt and
   allowlisted attachments by native messages in bounded batches. Reconcile
   delivery and verify each digest in the authorized A05 workspace. Resolve
   trusted sender, recipient and root identities from native/operator state.
2. Instantiate `tutoring.continuous.Session` with that receiver, the explicit
   execution grant and a resolver for its current value. Deferred/null plans
   stop here. Persist the initial checkpoint and serialize effects per session.
3. Recover the exact checkpoint and call `prepare`. Dispatch only its packet
   for one native tutor turn, and retain the digest and response. Before sending,
   match the response to the current packet digest, validate its output schema,
   and reconcile the latest authorized checkpoint. Use trusted delivery to present the learner-facing turn and record the actual event ID
   and measured cumulative times via `tutor_turn`. Reconcile ambiguous sends
   before repeating any effect. Activity and completion markers are operator
   checkpoint events and are not learner responses.
4. A participation request persists a waiting checkpoint. Return control and
   wait for a separate authenticated inbound event tied to that checkpoint.
   `learner_turn` reads only the external resolver. A synthetic lab participant
   needs explicit operator authorization and must be independent of the tutor.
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
