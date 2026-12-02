# Learning goal clarification and source governance

**Status** · Future architecture proposal. The [approved Foundation](DECISIONS.md) and [Research Contract v1.1.0](../contracts/research/README.md) continue to use official-first. The proposals below require explicit approval before changing governance or adopting a versioned contract extension.

## A00 clarify-learning-goal

A00 should turn a short request such as “I want to prepare for AI-901” into a validated, persistent specification and bounded assignments. Detailed manually engineered assignments serve development and acceptance today. The learner should be able to describe the desired outcome naturally.

The future workflow resolves the authorized learner deterministically before accessing learner context. Creating a goal requires explicit learner-level authorization for goal creation. Work on an existing goal requires an explicit learner and goal binding. When the goal is ambiguous, ask for a selection before accessing goal-specific records. Natural-language interpretation can clarify intent within that authorized scope. [ADR-011](adr/ADR-011.md)

1. Interpret intent and identify the goal type.
2. Recover relevant, authorized learner context and reconcile information already established.
3. Apply approved defaults and surface material ambiguities or missing requirements.
4. Ask only necessary questions. Reuse known answers and defer questions until their answers affect the next authorized action.
5. Produce a structured specification with field-level provenance. Distinguish explicit operator input, established context, approved defaults, inference and unresolved assumptions. Preserve the source and rationale for each.
6. Validate completeness for the next step, check authorization and record approval status. Pause affected work while material ambiguities remain. Inferences confer no permission.
7. Persist the approved revision and generate bounded assignments for specialized agents from that revision. Reference the goal, permitted evidence, scope, constraints, expected outputs and relevant acceptance gates.

Avoid questionnaires when the goal and context suffice. Changes to objective, authorized scope, expenses or source permissions require explicit authorization. A00 coordinates and checks completeness within its approved remit. Apply [ADR-010](adr/ADR-010.md) to semantic interpretation and deterministic authorization gates.

## Conceptual Learning Goal Contract

| Area | Proposed fields |
|---|---|
| Identity and intent | Durable learner ownership binding, goal identity and revision, objective, goal type, expected outcome and target examination or curriculum where applicable. |
| Scope and material | Inclusions and exclusions, primary materials and specific editions, source governance policy and authorized complementary research. |
| Learner context | Relevant preferences, availability, prior knowledge and constraints, referenced from authorized records. |
| Governance | Execution and budget bounds, permission and approval state for the revision, field-level provenance and unresolved assumptions. |

Support professional certification, academic examination, textbook-based study, professional development and exploratory learning. Required detail depends on the type and next assignment. A versioned contract and final schema are deferred.

## Source governance

| Proposed policy | Priority and authority |
|---|---|
| official-first | Prioritize official and authoritative sources. This remains the current AI-901 policy. |
| user-material-first | Prioritize operator-provided materials and use complementary research only as authorized. |
| user-material-only | Restrict acquisition to authorized supplied materials. |
| reference-first | Prioritize a selected reference, textbook, standard or specific edition. |
| exploratory | Establish reliable sources without a predefined primary reference. Source access remains permission-bound. |

Record primary curricular sources, primary references, complementary sources, excluded sources and unverified sources. Record authorized external research separately as a permission with scope and constraints. Preserve provenance, edition, version, terminology, applicability and curricular bounds. Complementary evidence must address the approved objective. Keep primary material attributable and preserve divergences rather than silently substituting online alternatives.

Curricular authority concerns what a course expects. Factual, scientific and clinical validity depend on evidence and applicability. Flag divergences, unsafe or outdated material and incompatible procedures for A02. A02 owns technical validation, curriculum mapping and validated publication. Keep examination expectations attributable and separate from any validated professional guidance. Teaching and assessment consume the validated, approved scope.

## Future document ingestion and scenarios

Evaluate specialized A01 skills first for authorized PDFs, lecture slides, academic documents, textbooks and editions, institutional procedures and protocols, and other supported learning materials. Bind identity and version to integrity evidence. Preserve page and section locators and context for tables, diagrams and illustrations. Record OCR uncertainty, partial extraction and unsupported regions. Apply copyright, licensing, confidentiality and retention rules before extraction and forwarding. Complementary research requires authorization. Preserve conflicts with separately attributable evidence for A02. Reconsider agent boundaries only if evidence shows the existing seven roles cannot meet the need.

The future nursing examination case uses professor-provided PDFs, slides and procedures as the curricular primary material. Identify the actual topics, preserve course terminology and procedures, and assess authorized complements for relevance and compatibility. Flag incompatible protocols before A02 review. Teaching and assessment should distinguish examination expectations from current scientific or clinical recommendations within the validated learning scope. See [future acceptance planning](ACCEPTANCE.md#planejamento-de-aceitação-futura) for this case, AI-901 clarification and textbook editions.
