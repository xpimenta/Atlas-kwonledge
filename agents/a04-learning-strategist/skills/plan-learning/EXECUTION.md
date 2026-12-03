# Prepared native execution guide — no execution authorized

Prerequisites for a separately authorized native run: supported OpenBot agent/skill
registration, current trusted registry/principal, actual Action 088
LearnerProfileUpdated 0.1.0 descriptor, exact curriculum 0.2.0 receipt and its original
A02 authorization/review inputs. Resolve these from trusted task state; do not use
repository fixtures or access frozen assessment keys. Verify package discoverability
and hashes through supported interfaces when deployment is separately authorized.
Missing study-time authorization is a stop condition; request an explicit budget.
Budget shape: authorization_id (trusted task receipt ID), binding (identity 0.1.0),
minutes (positive integer, at most 1440). It authorizes only this bounded study session;
it does not establish recurring availability or authorize follow-up execution.

Use the existing Python environment containing the locked jsonschema dependency.
Call the synchronous thin helper (no CLI/SDK/framework added):

```python
from contracts.learning_plan.plan import complete
handoff = complete(root, current_registry, principal, profile_descriptor,
                   curriculum_reference, curriculum_authorization,
                   original_a02_unit_inputs, authorized_budget, native_plan_callback)
```

The native callback receives deep copies (verified_profile, verified_curriculum,
authorized_budget), makes exactly one semantic planning turn following SKILL.md and
returns the schema draft. It receives no independent assessment keys. No semantic
callback has been executed by Action 089. The caller authenticates these inputs and
synchronous callback; authorization_id is a trusted task reference, not a signature.

Persist the returned LearningPlanUpdated descriptor in trusted task state. It contains
the exact immutable plan receipt, binding and the complete teaching draft: objective
priorities, method, session activities/knowledge receipts, provisional experiment,
independent follow-up requirements and gaps. No A05 implementation or delivery occurs.
A future A05 consumer must reauthorize, verify the plan digest/binding, compare the
teaching_context with the stored draft, and reverify exact knowledge reuse before reads.
A handoff is an interface, not proof of confidentiality or successful teaching.

Retry with identical trusted inputs to recover: all upstream chains and current grants
are checked, then the stored plan is validated and returned without semantic planning.
After ambiguous write acknowledgement, verify/retry the same identity; never invent
a new task ID to bypass collision. If interruption precedes durable publication, no
completed plan exists and the callback may need repeating; exactly-once semantics for
an unpersisted model response are not claimed. Changed budget/source yields a new plan.
Record actual runtime observations separately. All AC remain OPEN, including AC-007/008.
