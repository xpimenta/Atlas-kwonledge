# Action 124 · Multi-learner and multi-goal MVP

Baseline `7f178e5ea7543e30d1a936a04f6cb65f73c7d399`.

## Action 123 evidence

Action 123 is recorded as partial operator-reported runtime evidence only. Its
runtime version, provider, event trace and artifacts were not independently
verified here. This action does not repeat its WhatsApp identity investigations
or infer authentication from message content, a quoted message, or a response
reference.

## Implemented increment

The A00 conversation ledger now creates a unique session identifier at start
and a unique, single-use response reference when preparing a message. The
reference remains bound by the durable effect/checkpoint and authenticated
participant route; it is correlation data and cannot authorize access. Inbound
events can correlate through the reference while retaining existing native
`replyTo` correlation. Durable message IDs recognize identical replay and reject
content/reference conflicts. Runtime receive timestamps may be unavailable;
the first received value is retained, and local processing observation time is
recorded separately. Unknown active/waiting intervals remain unknown, and the
elapsed execution budget still requires an observed local clock.

Identity 0.2.0 extends 0.1.0 with a terminal goal state and optional explicit
data-class label; the 0.1.0 schema and bindings remain readable. A00 now exposes
goal creation, authorized goal listing and selection, suspension, resumption and
completion. Goal selection records per-goal assignments in the participant's
durable registry entry, requires distinct assignment IDs across learners/goals,
interrupts an active pending interaction before switching, and can restore that
goal's checkpoint later. A00 enforces at most one non-interrupted active
session per learner across registered assignments. Each learner and goal retains
separate assignment checkpoints and existing specialist artifacts remain bound
to their original learner/goal.

The A00 conversation boundary requires identity 0.2.0 and `data_class: synthetic`
for all learner operations. Synthetic operator-attested inbound events retain
their explicit provenance and are never promoted to native metadata. Missing or
restricted data-class labels are blocked. Native participant authorization
remains mandatory for every event.

## Open requirements and limits

The operator remains the serialized writer for lifecycle updates; this does not
provide distributed compare-and-swap or authentication of the operator identity.
Goal selection and A00 assignment grants must be explicitly prepared for each
goal. Specialist artifact custody still depends on the existing role-specific
authorization boundaries. These offline tests do not establish native runtime
identity, confidentiality, semantic learning outcomes or production readiness.

No native WhatsApp adapter, deployment or real learner data is included. The
minimum remaining WhatsApp integration requirement is a supported installed
runtime adapter that supplies an authenticated participant route, stable
message ID, native quoted-message ID when available, and separately observed
runtime receive time; it must pass these into the A00 boundary while maintaining
current deterministic authorization. Operator-attested laboratory observations
must remain explicitly labelled with their true provenance.

## Verification

Bounded cProfile comparison of `test_changed_projection_during_turn` on Python
3.9.6 / jsonschema 4.25.1: unchanged baseline 74.7 seconds and 333M calls;
working tree after the recovery fix 43.9 seconds and 197M calls. The baseline
confirms the slowdown predates Action 124. Reconstructing session history now
checks the exact upstream plan and current authorization before and after the
chain, rather than repeating the full upstream proof at every predecessor. Each
checkpoint, transition, digest and guarded read remains validated.

The full serial offline suite passed all 360 tests. After final changes to A00,
the affected orchestration (26) and tutoring (24) suites passed again; combined
final suite results cover 362 distinct tests across assessment (45), contracts
(47), curriculum (11), extraction (82), identity (11), learner profile (54),
learning plan (52), orchestration (26), review (10), and tutoring (24). The
identity suite (11) passed in the full run and its inputs were unchanged.
All 33 schemas validated, `pip check` found no broken requirements, and
`git diff --check` passed. No native or runtime claim is made by this source-only
increment.
