# Learner Identity and Ownership 0.1.0 — Action 073

Foundation for ADR-011 and ADR-012; synthetic design-time state only. No authentication, database, execution framework or A06 implementation. Existing knowledge contracts remain unchanged.

Identity 0.2.0 preserves the 0.1.0 contracts and adds the terminal `completed`
goal state plus an optional `data_class` label for synthetic or restricted
learners. A00 conversational lifecycle APIs append registry revisions for goal
creation, listing, selection, suspension, resumption and completion. Goal
creation still requires separate explicit grants before access or processing.
Only operator-attested synthetic events are accepted for 0.2.0 learners marked
`data_class: synthetic`; missing labels and restricted learners are blocked from
that laboratory path. The label is provenance supplied by the trusted operator,
not an authentication claim.

[Schema](identity-0.1.0.schema.json) defines five explicit contracts:

| Contract | Responsibility |
|---|---|
| registry | Durable learner IDs, goal IDs and their single owner, plus explicit principal/learner/goal/operation grants. Revision identifies the operator-controlled state snapshot. |
| request | Exact principal, learner, goal and operation; no default learner or inferred goal. |
| binding | Learner and goal carried by downstream records, delegations and recovery. |
| envelope | Versioned binding, artifact type and role-specific payload. Payload semantics remain each future skill's responsibility. |
| public_reference | Public validated knowledge locator with provenance, reuse permission and explicit applicability to destination goals. No originating learner fields permitted. |

See [identity 0.2.0 schema](identity-0.2.0.schema.json) for the backward-compatible
goal-completion and learner data-class extension.

IDs are opaque, durable and never reused or derived from display names, role instances, channels or conversations. Goals cannot transfer ownership by editing a record: authorize a new goal and handle migration separately. Registry changes require operator authorization, a new revision and preservation of historical snapshots; this increment supplies no registration or lifecycle mutation API. The fixture is a trusted synthetic operator authorization, not evidence of real identity.

## Lifecycle

`active` alone permits operations. `unresolved` means identity, ownership or authority has not been established; `ambiguous` means competing resolutions exist; `suspended` is a temporary block pending explicit authorized restoration; `revoked` terminates the binding and requires a newly authorized binding to resume. Identity 0.2.0 adds terminal `completed` for goals. Missing rows and duplicate matches fail closed, even identical duplicate grants. A state on any learner, goal or grant blocks its affected operation. Suspended or revoked pending work must not resume using its prior authorization. Export, deletion, backups and channel enrollment remain future contracts.

## Deterministic interface

[authorization.py](authorization.py) uses the existing JSON Schema dependency and deterministic `require` utility. Trusted callers supply current registry state and principal from an authorized source; text, model output and artifact fields cannot establish that trust. `authorize(registry, request)` resolves exactly one active learner, owned goal and grant, checks the explicit operation, and returns a binding. Its return is not a reusable authorization token.

`guarded(current_registry, request, resource_binding, effect)` checks the current state and exact resource ownership before invoking the callback. Use `context.read` before retrieving context and `learner.process` before model processing. `persist(...)` requires `artifact.persist`, checks the envelope binding before the writer callback, and supplies a defensive copy. Future writers must apply existing immutable persistence and integrity utilities. No learner-specific storage is introduced here. Callers must serialize state updates with effects: this local check supplies no cross-process transaction or protection against a malicious caller bypassing it.

`reuse_public(...)` requires `knowledge.reuse` for the destination and returns only provenance and digest. The trusted producer must independently verify publication, original bytes/digest, reuse rights and applicability before declaring a reference public and validated. This helper validates declarations, not factual truth. Public reuse never authorizes reading originating learner state. Private knowledge and derivatives retain their learner scope.

## Future skills

| Role | Required interface and authority |
|---|---|
| A06 | Explicit learner/goal; authorize read, process and persist separately; emit bound assessment and competency records; retain grade authority and answer-key separation. |
| A03 | Read only authorized evidence; emit bound profile/analysis; no grade modification. |
| A04 | Read authorized profile/curriculum; emit bound plan/experiment; no assessment modification. |
| A05 | Read authorized plan and teaching context; emit bound session; no early independent answer-key access. |

Operation grants do not confer role authority: the caller must enforce the existing role matrix and role-specific context projections. This increment does not implement these skills or answer-key access controls. Learner-level summaries initially require explicit goal-scoped evidence operations for every included goal; no wildcard or cross-goal permission exists. Revalidate at access, processing, persistence and future dispatch/delivery/retry/recovery boundaries. Propagate exact bindings, versioned registry revision and artifact integrity references in future assignments; never infer identity from paths. Profile envelopes are goal scoped in this minimum profile.

[Synthetic fixture](../../tests/identity/fixtures/registry.json): two learners, three goals, including two goals for learner A; `ai901-a` is the upcoming diagnostic target. No real learner data. The sole synthetic operator has explicit per-goal grants; role-specific runtime principal enrollment remains pending.

Run `.venv/bin/python -m unittest discover -s tests/identity -v` from repository root. Offline validation proves logical ownership checks only. Effective runtime confidentiality, trusted principal resolution, native integration, concurrency and delayed delivery require separate validation under ADR-011 before private data admission.

The fixture's AI-901 diagnostic scope is synthetic speech recognition/synthesis, following the existing partial curriculum example. It establishes ownership only; it does not assert readiness, mastery, exam coverage or an assessment result.
