# Bounded prospective execution — prepared, not executed

This guide requires a separately authorized synthetic native run. Action 106 does
not authorize installation, dispatch or execution. Keep all acceptance criteria open.
Use registered subscription accounts normally: subscription-covered operations need
neither separate billing telemetry nor repeated financial confirmation. Purchases,
paid API credits and separately billed services require explicit authorization.

1. Confirm native A06 identity, target provider/version, current registry/principal,
   exact verified A04 0.2.0 plan and its complete original verification inputs.
   Confirm the authorized original artifact root and all transitive dependencies
   are readable in the actual agent workspace before dispatch. Stop on missing
   dependencies; do not copy artifacts or build transport/storage infrastructure.
2. Obtain a distinct trusted assessment scope authorization, with learner/goal,
   competency, curriculum, assignment_id and prospective={authorization_id, plan}.
   Defer itself grants no permission for assessment, intervention or tutoring.
   Use a new synthetic assignment ID with assessment contract 0.4.0. Provide
   `--prospective-verification` containing {previous, verification} (the original
   A04 predecessor handoff and original A04 verification bundle) and the existing
   CLI's --workspace-root, --registry, --principal, --assignment, --upstream,
   --evidence-status and --scope-authorization flags to every command.
3. Run `prepare`; if no recovered assessment exists, native A06 independently
   generates items with frozen rubric using only verified curriculum inputs.
   Run `freeze` with the native keyset JSON on stdin. Keep the assessment private
   until membership succeeds. Do not show or collect learner answers yet.
4. Run `membership-input`. On existing_receipt, recover it without selection.
   Otherwise give only rubric and rules to a fresh native A06 selection context.
   Classify every criterion, evaluating inclusion AND exclusion rules and construct
   alignment. Return the decision array specified in PROSPECTIVE.md. Stop on any
   ambiguity or mismatch, without retry. Run `freeze-membership` with that array
   on stdin, then `verify-membership`. Preserve the exact receipt and digest.
5. Only now present the learner projection. `submit` requires verified membership,
   including for an empty answer set. Use one serialized operation per assignment.
   Never introduce a historical response, previous grade or tutor history.
6. Run `grade-input --responses-sha256 ...`. In a fresh independent native context,
   give the grader ONLY its packet's frozen keyset and current responses/digests.
   No plan, selection, hypothesis, threshold, expected result or previous grade.
   Run `complete` with grading JSON on stdin and the exact response digest.
7. Verify assessment/result and membership receipts and bindings. Preserve missing
   responses as not met with fixed membership denominator. Missing or invalid grades
   and other unevaluable conditions stop future evaluation. Do not evaluate the
   experiment in this increment or dispatch A03/A05 automatically.
8. Recreate the helper in a fresh process and recover membership and result without
   semantic callbacks. Test lost ACK only in a separately authorized synthetic run.
   Before durable write, ambiguous completion requires manual reconciliation, not
   regeneration or retry. Report observed native evidence separately from offline
   guarantees. No acceptance closure or claim of effective runtime confidentiality.
