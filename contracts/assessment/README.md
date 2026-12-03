# A06 diagnostic contracts 0.1.0

[Schema](assessment-0.1.0.schema.json) contains strict, versioned `$defs`:

| Definition | Purpose |
|---|---|
| `assignment` | Synthetic learner/goal, competency, authorized knowledge/curriculum hashes and explicit simulated/runtime evidence status |
| `item`, `key`, `keyset` | Three short answers, objective/support, fixed expected answers and two binary one-point criteria per item; assessor-only |
| `assessment` | Separate learner projection: identity, questions, instructions and frozen key digest; no rubric/key text |
| `responses` | Exact learner/goal/assignment/assessment binding, answers or explicit absence through omitted IDs |
| `grading` | Native A06 judgments bound to key/response hashes, exact criterion IDs, excerpts and rationales |
| `result` | Immutable A06 per-item observations and aggregate, with exact provenance receipts |
| `handoff` | Versioned local AssessmentCompleted descriptor with exact result/evidence references |
| `competency-evidence` | A03 handoff evidence with dimension observations, coverage gaps and explicit limits |

Use [diagnostic.py](diagnostic.py), CPython 3.9+ with the existing
`tests/contracts/requirements.txt` dependencies. No new dependencies or execution
framework. The Python API has no semantic grader: the native A06 supplies `generate`
and `judge` as described in the [execution guide](../../agents/a06-independent-assessor/skills/diagnose-competency/EXECUTION.md).
The thin CLI exposes `prepare`, `freeze`, `submit`, `grade-input` and `complete`
for supported native turn handoffs; it makes no model calls.
`verified_context` reconstructs and verifies existing A02 artifacts; arbitrary
callbacks, principals, current registries and runtime-status declarations are
trusted caller inputs, not authenticated by this helper.

All persisted documents carry the identity 0.1.0 binding. Assignment IDs are bounded
path-safe tokens. Fixed paths are learner/goal/assignment scoped. Each stage uses
existing no-overwrite publication, collision comparison, read-back and bounded
workspace reads. Exact replay preserves bytes. Hash references bind artifacts;
they do not establish authorship or prevent an authorized filesystem writer from
coherently replacing a whole chain. Retain returned receipts in trusted task state,
particularly the submitted response SHA-256 required by `complete`.

Three dimensions each have one item worth 2 points. Missing answers earn 0 and keep
the denominator at 6. Per-criterion Boolean judgments give 0/1/2 per item. Percentage
and initial Portuguese classification use the existing requirements' thresholds.
The classification describes this immediate, small sample only. No official exam
score, comprehensive coverage, isolated reasoning measurement, mastery or retention
claim follows. Qualitative grading and semantic support/ambiguity checks are model
judgments; deterministic checks establish structure, excerpt membership and arithmetic.

The reused curriculum fixture validates only (simulated) recorded-audio recognition
and transcription. Synthesis has no contribution and MUST NOT be assessed. Even a
perfect score stays `mastery=insufficient-evidence`, `retention=not-assessed`,
`coverage=partial`. Scenario application is narrow near transfer; understanding and
application prompts ask for explanation, but this tiny test cannot prove a learner
is not recalling a rehearsed explanation. No learner characteristics are inferred.

Run from the repository with its existing environment:

```sh
.venv/bin/python -B -m unittest discover -s tests/assessment -p 'test_*.py' -v
PYTHONPATH=. .venv/bin/python -B tests/assessment/example.py
```

The [example](../../tests/assessment/example.py) reuses the A02 fixture and identity
registry unchanged, generates artifacts in a temporary workspace and removes it.
Predetermined expectations are established before submission: correct recall 2/2,
incorrect understanding 0/2, partial application 1/2; total 3/6 = 50%, Básico. These
are synthetic software test doubles, not observed native generation/grading quality.
[Saved local output](../../tests/assessment/fixtures/example-0.1.0.json) records the
same simulated status. [Tests](../../tests/assessment/test_diagnostic.py) exercise
negative inputs, authorization changes, integrity, immutability and recovery.
