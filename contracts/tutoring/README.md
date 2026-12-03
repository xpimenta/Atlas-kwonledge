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
