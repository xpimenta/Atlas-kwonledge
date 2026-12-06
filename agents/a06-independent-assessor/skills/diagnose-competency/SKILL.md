---
name: diagnose-competency
description: Independently assess one synthetic learner on one explicitly authorized covered competency using native semantic item generation and frozen criterion-based grading. Not tutoring, profiling, adaptive exams or retention testing.
metadata:
  version: "0.4.0"
---

# Diagnose competency

Follow [EXECUTION.md](EXECUTION.md). Use native A06 reasoning for the two semantic
operations; deterministic Python only validates, aggregates and persists.
Load the exact authorized A02 lineage and identity bindings. Recover existing
artifacts before invoking semantics. Keep keys out of learner and tutor context.
Publish traceable observed performance for A03 without changing its role.

For assessment 0.3.0, use the complete verified curriculum 0.2.0 with its original
unit lineage, separate trusted scope authorization and current learner/goal
permissions. Reuse public knowledge only with explicit authorization for each unit.
For each item and each criterion, cite verbatim excerpts from units in its
objective contribution's supporting_units. Consider all gaps, limitations and
unresolved contradictions. Unit count cannot establish adequacy. If three
defensible items and six criteria cannot be supported, stop before freezing or
scoring. Identity stays 0.1.0. Historical assessments 0.1.0 and 0.2.0 remain supported.

For an explicitly authorized prospective metric, use assessment 0.4.0 and
[PROSPECTIVE-EXECUTION.md](PROSPECTIVE-EXECUTION.md). This is a separate permission,
not an implication of an adaptive defer decision. Preserve historical profiles.
