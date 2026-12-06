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
   only [generation packet](GENERATE-0.5.0.md) plus prepared data to fresh A06.
   Stop on insufficient evidence; record references and missing coverage, no final
   assessment. `freeze < keyset.json` validates/publishes the rubric immutably.
   Its returned learner projection remains PRIVATE until step 5 succeeds.
5. `membership-input`: recover existing_receipt without selection. Otherwise send
   only [selection packet](SELECT-0.5.0.md) plus rubric/rules to fresh A06.
   `freeze-membership < decisions.json`, then `verify-membership`. Preserve receipt,
   exact member pairs and fixed denominator before presenting any questions.
6. Present only learner projection; collect synthetic responses with expectations
   established separately beforehand. `submit < responses.json`; retain its digest.
   Even empty submissions require membership. Serialize operations per assignment.
7. `grade-input --responses-sha256 <receipt digest>`: recover existing_handoff
   without grading. Otherwise send only [grading packet](GRADE-0.5.0.md) plus packet
   to a fresh A06 context. `complete --responses-sha256 <digest> < grading.json`.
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
