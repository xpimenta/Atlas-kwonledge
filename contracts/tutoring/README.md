# A05 tutoring contracts 0.1.0

Session and report have standalone Draft 2020-12 schemas (no external resolver).
LearningPlanUpdated 0.1.0 is consumed unchanged. The thin Python Session helper reuses
A04 recovery, A02 publication/reuse and identity guards. No semantic callback or conversation
engine: native skill owns dialogue and evidence judgments; trusted caller owns authority,
actual measurement and transport. Session snapshots form immutable numbered prefixes;
conflicting next revisions fail closed. Latest receipt belongs in durable trusted task state.

Reports embed all turns, planned context, actual measured totals (or explicit unknown),
exact references and complete/incomplete activity indexes. Observations identify evidence
and inference separately. Structured guarantees do not establish truthful utterance capture,
semantic scope adherence, summary entailment or secure isolation from assessor keys.
LearningSessionCompleted 0.1.0 is a receipt-only handoff to A03/A06, including interruption;
no longitudinal interpretation, assessment execution or strategy adaptation is implemented.
See the [native guide](../../agents/a05-personalized-tutor/skills/tutor-session/EXECUTION.md).

Action 120 adds the opt-in [continuous tutoring API](continuous.py) for exact
A04 plans 0.3.0. Its 0.2.0 checkpoints and reports record external event IDs,
separate cumulative elapsed/active/waiting measurements, and actual exposure.
The historical 0.1.0 API and schemas remain available.
[Native guide](../../agents/a05-personalized-tutor/skills/tutor-session/CONTINUOUS-EXECUTION.md).

Action 126 adds `prepare_output` / `recover_output` / `finalize_output` to the
continuous API. Prepared semantic output is immutable per exact predecessor,
bound to the original packet and complete execution plus A00 session ID. It
contains no delivery ID or exposure. Only the trusted delivery adapter supplies
actual evidence for finalization. Historical `tutor_turn` remains available;
its ID must already represent actual delivery for exposure kinds. A00 checks
current authorization and elapsed budget before delivery and finalization.
