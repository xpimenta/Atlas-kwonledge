# Learner profile 0.1.0

The independent learner-profile-0.1.0.schema.json is enforced by profile.py: immutable
source descriptor, exact original result/evidence, identity binding, evidence status
and seven required nonempty analysis categories. Every claim cites a resolvable
JSON pointer into a digest-verified A06 artifact. Unknowns and absent evidence cite
the assessment's limits rather than claiming that a trait was measured.

The caller authenticates the descriptor, current registry and principal. Digests
establish integrity, not authorship. Provenance validation checks A06 schemas,
assignment/ownership, evidence/result linkage and identical original observations;
it does not reopen scoring or inspect the key. Native semantic validity remains
unverified. Publication uses existing bounded reads and immutable collision checks.

# Longitudinal profile 0.2.0 — Action 097

`longitudinal.complete(root, registry, principal, sources, verification, analyze)`
adds one bounded transition from a historical 0.1.0 profile to an immutable 0.2.0
profile. `sources` follows the independent, self-contained JSON Schema. `verification`
contains the existing A05 inputs (`curriculum`, `a02_authorization`, `inputs`,
`execution`) and `assessment_scopes` keyed `initial` and `subsequent`, authenticated
by the caller. The callback receives verified context, numerical comparison and
experiment disposition, once. No new framework or dependency is introduced.

Exact descriptors, assignment/assessment/response/result/evidence references,
current authorization, A02 provenance, A04 recovery and the full terminal A05 chain
are checked with existing utilities. Key references remain opaque: no key is opened
and grades are never recalculated. Original artifacts are referenced, not rewritten.
Chronology is a separately authorized caller attestation, strictly ordered and bound
to descriptor digests; timestamps are not inferred from paths or artifact status.
Procedural limitations have their own digest-bound, identity-bound, reported-runtime
record and must never be inserted into an A06 result or presented as audited facts.
Authorization IDs identify caller-authenticated attestations; they are not signatures.

The current experiment contract has no unambiguous applicable-criterion membership.
This increment therefore always emits `unevaluable`, reason
`criterion-membership-not-unambiguously-defined`, `success: null`. It never uses the
overall score as the experiment metric. Numerical differences preserve the A06
numbers; comparability is a separate native judgment. Hypothesis updates must cover
each prior hypothesis exactly once with a supported/challenged/inconclusive disposition.
References resolve structurally; entailment, completeness and pedagogical quality
remain unverified native semantic responsibilities.

Recovery uses the same sources and revalidates current authority, digests and context
before returning an existing publication without semantic work. An acknowledgement
lost after immutable publication is recoverable. Failure before durable publication
has no completed analysis to recover: stop and reconcile manually; no automatic
semantic retry or promise of exactly-once model execution.

The A04 0.2.0 handoff includes the exact new profile receipt and predecessor descriptor,
with `adaptation: A04-decision-required`. A04 must dispatch by contract_version,
reauthorize and verify both receipts and longitudinal provenance, preserve scores,
uncertainty and experiment unevaluability, then seek the evidence needed for its
own subsequent decision. No strategy choice or A04 adaptation is implemented.
`plan.complete` continues accepting historical 0.1.0 only; do not coerce 0.2.0 into
that shape. Repeated 0.2.0→0.2.0 updates are outside this bounded increment.

## Action 114 — prospective longitudinal 0.3.0 (opt-in)

Use `prospective.complete(diagnostic, assessment_handoff, membership_receipt,
procedural_reference_or_None, analyze_packet)` with the original authenticated
A06 Diagnostic inputs. The exact adaptive plan identifies the prior longitudinal
profile; all prior contracts remain unchanged. The callback receives the complete
packet and returns only `analysis` from learner-profile-0.3.0.schema.json.
Numerical threshold does not establish experimental validity. Missing procedure
preserves an unevaluable outcome. Existing A04/A05 consumers are not extended.
[Research, controls and limitations](../../docs/A114-PROSPECTIVE-LEARNING-ANALYSIS.md)
· [Native procedure](../../agents/a03-learning-analyst/skills/analyze-learner/PROSPECTIVE.md).

## Action 116 — custódia nativa, perfil 0.4.0

Para roots distintos, usar `assessment.custody.issue` **em A06**, entregar recibo
0.1.0 e documentos enumerados por ficheiros geridos nativos e chamar
`assessment.custody.Received(...).complete(analyze)` **em A03**. A03 não recebe
Diagnostic nem abre gabaritos; publica no seu root. `trusted_delivery()` é estado
externamente autenticado e autorizado, nunca inferido dos hashes ou do JSON.
O novo perfil/handoff 0.4.0 regista custódia de origem e destino e distingue
atestação confiada de verificações públicas reproduzidas. Os contratos históricos
e a aritmética da métrica ficam preservados; A04/A05 não são estendidos.
[Investigação, contrato, guia nativo e limites](../../docs/A116-CROSS-AGENT-ARTIFACT-CUSTODY.md).
