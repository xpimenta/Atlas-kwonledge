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

## Action 077 — assessment 0.2.0

The [0.2.0 schema](assessment-0.2.0.schema.json) adds explicit authorized competency
and curriculum scope; 0.1.0 and its saved speech example remain unchanged. Shared
item, criterion, judgment and score definitions reuse 0.1.0. Identity stays 0.1.0.
`VERSION` remains the historical API/example default; dispatch and storage use the
assignment's exact supported version. No migration or rewriting of old artifacts.

New assignments use path-safe learner/goal IDs, the existing A02 competency object
and full `curriculum_authorization`. Supply a separate trusted `scope_authorization`
API argument or CLI `--scope-authorization` file matching exactly assignment ID,
binding, competency, both path+hash references, curriculum authorization and optional
`public_knowledge`. This is an operator-controlled authorization input, not a model
output or an authentication mechanism. An unrelated goal's curriculum is not admitted
by a matching title or a general operation grant. The legacy A02 schema has no learner
binding; the exact scope authorization explicitly binds its references to this goal.

Before semantic generation/grading, context validation checks exact authorized
competency, full curriculum authorization/scope/objective set, validated-unit link
and canonical record digests. Item validation checks authorized objective membership
as well as the existing non-null contribution and excerpt requirements. These are
deterministic bindings, not an additional semantic review layer. Full A02 lineage
verification still belongs to `verified_context` inside the guarded context loader.

For public knowledge require identity 0.1.0 `public_reference` in `public_knowledge`:
validated/public/reuse-authorized, original provenance, exact knowledge hash and
explicit applicability to the target goal. Every guarded operation rechecks current
`knowledge.reuse` permission and applicability, including replay. Public upstream
data must remain `authorized-public`; assignment/assessment data remains
`authorized-synthetic`. Omitting reuse authorization cannot turn public knowledge
into synthetic knowledge. Public reference assertions and current registry/principal
still depend on the trusted caller; hashes do not authenticate their origin.

The prepared image goal and Lab resolution steps are in the
[execution guide](../../agents/a06-independent-assessor/skills/diagnose-competency/EXECUTION.md).
Actual Action 071 artifacts are intentionally external and were not accessed.
The [scope regressions](../../tests/assessment/test_scope_binding.py) use simulated
fixtures only; the image context loader is a controlled test double, not runtime
validation or evidence of sufficient diagnostic content. Three-item adequacy is a
native generation judgment for the subsequent experiment. Insufficient coverage
stops the run without a keyset or score; no new result type or scoring method.

## Action 080.B — assessment 0.3.0

The [0.3.0 schema](assessment-0.3.0.schema.json) adds multi-unit support. The
assignment and independent scope authorization fix the curriculum 0.2.0 receipt
and its full authorization, including the exact unit set. The context loader
supplies original unit inputs to A02 verification. Each item and each criterion
binds one or more verbatim excerpts to validated unit digests in the objective
contribution's supporting units. A03's local evidence keeps the exact curriculum
receipt and preserves the gaps, limitations and contradictions. Scoring and
the separate learner projection follow the historical rules. See the [native
procedure](../../agents/a06-independent-assessor/skills/diagnose-competency/EXECUTION.md).

## Action 106 — prospective assessment

[Assessment 0.4.0 and membership 0.1.0](PROSPECTIVE.md) add separately authorized
prospective criterion selection, immutable membership receipt and response-boundary
enforcement. Historical assessments are unchanged. [Bounded native guide](../../agents/a06-independent-assessor/skills/diagnose-competency/PROSPECTIVE-EXECUTION.md).
All acceptance criteria remain open; no native execution or deployment occurred.

Action 109 adds opt-in [targeted prospective assessment 0.5.0](TARGETED.md): bounded
variable counts, evidence-driven cognitive dimensions and rubric-derived points.
Historical 0.1.0–0.4.0 contracts/results, adaptive plan and metric remain unchanged.

## Action 116 — recibo de custódia 0.1.0

`custody.issue` verifica a cadeia completa no limite A06 autorizado e enumera uma
projeção pública limitada, ligada por digest ao destinatário e à custódia de origem.
Não transfere ficheiros nem copia gabaritos. Mensagens/anexos geridos nativos
transportam o recibo e a projeção; A03 valida a evidência complementar e publica
no próprio root. Hashes não autenticam o emissor.
[Contrato e execução preparada](../../docs/A116-CROSS-AGENT-ARTIFACT-CUSTODY.md).

Action 120 accepts exact A04 0.3.0 plans in the 0.5.0 prospective path through
[A04 execution custody](../learning_plan/execution_custody.py), with a current
assessment scope resolver and an authenticated external submission resolver.
The A06 producer issues the existing custody receipt for continuous A03 0.4.0.
[Native guide](../../agents/a06-independent-assessor/skills/diagnose-competency/CONTINUOUS-EXECUTION.md).
