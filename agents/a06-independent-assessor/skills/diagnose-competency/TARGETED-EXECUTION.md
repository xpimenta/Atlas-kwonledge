# Targeted prospective native guide — prepared, not executed

Action 109 authorizes source work and offline tests only. A subsequent native run
requires its own authorization. Keep every acceptance criterion open. Registered
subscription use needs no billing telemetry or repeated financial confirmation;
purchases, paid API credits and separately billed services require authorization.

1. Preflight native A06 identity/provider/version, current registry/principal,
   original artifact-root access and all transitive A02/A04 inputs. Missing access
   stops; do not copy artifacts or create transport/storage infrastructure.
2. Prepare a NEW assessment 0.5.0 assignment and separate trusted scope authorization
   with purpose=targeted-evidence, exact learner/goal, competency, curriculum,
   curriculum_authorization and prospective={authorization_id, plan}. Preserve the
   exact existing A04 0.2.0 plan and original {previous, verification} bundle. Defer
   grants no assessment authority. Do not migrate 0.4.0 artifacts or reuse its ID.
3. For every existing CLI command (`python -B -m contracts.assessment.diagnostic`),
   supply --workspace-root, --registry, --principal, --assignment, --upstream,
   --evidence-status, --scope-authorization and --prospective-verification. Upstream
   is the original ordered A02 unit-input array; verification is the original A04
   bundle. Use the existing environment. Status describes actual upstream evidence.
4. `prepare`: recover existing_assessment without generation. Otherwise dispatch
   the complete checked generation envelope to fresh A06; its instructions come
   from [GENERATE-0.5.0.md](GENERATE-0.5.0.md).
   Stop on insufficient evidence; record references and missing coverage, no final
   assessment. `freeze < keyset.json` validates/publishes the rubric immutably.
   Its returned learner projection remains PRIVATE until step 5 succeeds.
5. `membership-input`: recover existing_receipt without selection. Otherwise send
   the complete checked selection envelope to fresh A06; its instructions come
   from [SELECT-0.5.0.md](SELECT-0.5.0.md).
   `freeze-membership < decisions.json`, then `verify-membership`. Preserve receipt,
   exact member pairs and fixed denominator before presenting any questions.
6. Present only learner projection; collect synthetic responses with expectations
   established separately beforehand. `submit < responses.json`; retain its digest.
   Even empty submissions require membership. Serialize operations per assignment.
7. `grade-input --responses-sha256 <receipt digest>`: recover existing_handoff
   without grading. Otherwise send the complete checked grading envelope
   to fresh A06; its instructions come from [GRADE-0.5.0.md](GRADE-0.5.0.md). `complete --responses-sha256 <digest> < grading.json`.
8. Check exact receipts, points derived from the rubric, unchanged plan/metric,
   missing-answer denominator, replay without semantics and current authorization.
   Record contract/runtime versions, available telemetry and absent fields. Do not
   send the A03 descriptor or evaluate experiment effectiveness in this increment.

No automatic semantic retries. Reconcile uncertain writes against durable artifacts
before continuing; immutable collisions require investigation. Independent contexts
are a functional requirement; confidentiality and effective access isolation remain
unverified runtime properties. Targeted results describe only observed performance:
coverage=partial, mastery=insufficient-evidence, retention=not-assessed. No global
classification, competency mastery, reliability or exam-readiness claim follows.

## Self-contained packets — Action 112

For 0.5.0, `prepare`, `membership-input` and `grade-input` now return a checked
semantic envelope: `stage`, `instructions`, `data`, `output_schema`. Recovery replies
(`existing_assessment`, `existing_receipt`, `existing_handoff`) remain operational;
never dispatch them. Send the entire semantic envelope to the fresh context, without
this guide, CLI arguments, registry, verification bundle or previous conversations.
The input data is the same authorized projection described above. Output remains
raw keyset / decisions array / grading JSON for the existing consuming commands.

The CLI runs `semantic_packets.check` before emitting each new envelope. Call it
again immediately before dispatch if a caller holds or transforms a packet. Missing
instructions, data fields, extra top-level evidence or incomplete/stale output
schemas stop dispatch. This is a deterministic contract check, not a semantic review
or an access-control boundary. Do not retry semantic generation automatically.

Output schemas are derived from authoritative assessment 0.5.0 keyset/grading and
prospective-membership 0.1.0 decisions definitions. Only reachable definitions are
expanded, including assessment 0.1.0 judgment; no external schema retrieval is
needed by the semantic context. Never attach the full membership schema: its metric
contains thresholds and experiment fields irrelevant to selection. Python data-only
helper APIs and historical CLI versions remain compatible.
