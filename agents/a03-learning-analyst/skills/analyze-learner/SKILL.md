---
name: analyze-learner
description: Construct initial or bounded longitudinal profiles from authorized evidence.
metadata:
  version: "0.4.0"
---

Initial mode: follow ../../AGENTS.md and EXECUTION.md. Use exactly one native semantic turn to
return all seven categories in contracts/learner_profile/profile.py. Each entry has
text and nonempty support: artifact (result or competency_evidence) and JSON pointer.
Cite the exact item judgments for performance, strengths and observed gaps. Mark
misconceptions only when supported; otherwise state insufficient evidence. Mark every
hypothesis provisional and state evidence needed to test it. Include coverage gaps,
uncertainty, unknown characteristics and evidence still required. Evidence references
are structural guarantees; semantic entailment remains native model judgment.

Action 097: dispatch explicitly by task. Initial analysis retains profile.py and
contract 0.1.0. Longitudinal analysis uses longitudinal.py and contract 0.2.0, with
all authorized descriptors and separate chronology/procedural references. Follow
LONGITUDINAL.md. One native turn returns the entire analysis object, including
comparability and one disposition per prior hypothesis. Do not select or adapt
methods, access keys, infer causal learning, mastery, retention or experiment success.

Action 114: opt-in prospective longitudinal mode uses prospective.py and contract
0.3.0. Follow PROSPECTIVE.md. The callback receives the self-contained packet and
returns only its authoritative analysis schema. Missing procedure remains
unevaluable even when the exact frozen metric reaches its threshold.

Action 116: cross-agent prospective mode uses assessment.custody.Received and
profile 0.4.0. A06 alone verifies full custody and issues a bounded receipt; A03
independently checks public evidence, membership and arithmetic and publishes in
its own root. Follow PROSPECTIVE.md and the Action 116 native guide. Authenticate
issuer/recipient/roots and exact receipt through trusted native/operator context;
never infer issuer identity from a hash. The preserved historical procedure is
PROSPECTIVE-0.3.0-HISTORICAL.md; its Diagnostic verification must stay inside A06.
