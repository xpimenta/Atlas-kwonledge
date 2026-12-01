# Research Contract v1.1.0

FIX-001 defines an offline contract for A01 research assignments and source catalogs. A catalog records discovery evidence for later technical validation by A02. Every source enters the catalog with `validation_status: pending_technical_validation`. The current OpenBot skill still follows its v1.0.0 output contract.

CR-013 and CR-014 are implemented and tested offline with synthetic fixtures. FIX-002 adopts the contract in the repository's v0.2.0 producer. Native deployment and verification remain pending. Version 1.1.0 is unreleased.

## Assignment and execution

A [Research Assignment](research-assignment-1.1.0.schema.json) requires `schema_version`, `assignment_id` and `learning_objective`. The identifier is a case-sensitive portable token of up to 64 characters. Its first character must be alphanumeric, with letters, digits, underscores and hyphens allowed thereafter. Include the approved objective and its scope verbatim.

The [Source Catalog](source-catalog-1.1.0.schema.json) embeds the original assignment object as `assignment` and retains `assignment_id` at the top level for lookup. Their identifiers must agree. Copy supplied optional fields verbatim, including explicitly empty arrays. Omit optional fields that were absent in the original assignment. Record the values applied to the run separately in `effective_preferences`.

| Assignment field | Effective value when omitted |
|---|---|
| `source_policy` | `official-first`, the policy approved in CL-004.1 |
| `languages` | `[]`, no assignment-specific language filter |
| `source_types` | `[]`, no assignment-specific source type filter |
| `research_constraints` | `[]`, no additional assignment-specific constraints |

Language requests use hyphenated ASCII language tags such as `en` or `pt-PT`. The schema checks their shape. Source type requests and additional constraints are lists of nonblank strings. The schema accepts only `official-first` as a structured source policy. Free-text `research_constraints` require runtime checks against project governance, the approved scope and the source policy before they are applied.

A producer generates a fresh lowercase UUIDv4 as `execution_id` for each independent run and preserves it when referencing that run. It records `agent_id`, `skill_name`, the skill's numeric `skill_version`, `started_at`, `completed_at`, `coverage_gaps` and `limitations`. Completion records the end of research and precedes serialization. Record access or tool limitations and unverified candidates that lack a verified identity URL in `limitations` or `coverage_gaps`. Identity verification and successful content retrieval are separate observations.

## Source identity and versions

1. Preserve the observed URL as `url`. Select a `verified_url` representing the resource, with a concise `identity_evidence` statement. Use an observed final URL or a publisher-declared canonical URL after verifying that it represents the same resource and preserves the relevant locale, edition and other selectors. Use the original URL when it has been verified as the identity URL. A search snippet alone is insufficient. A verified identity may have blocked or unverified access to its content.
2. Use an absolute ASCII HTTP(S) URI with a host and without userinfo. Use ASCII DNS spelling for internationalized hosts and percent encoding where needed. Lowercase the scheme and host, omit the default port (80 for HTTP or 443 for HTTPS), render other ports as decimal, and represent an empty path as `/`. Preserve path case, trailing slashes, dot segments, percent escapes, query ordering, repeated keys, fragments and empty query or fragment delimiters. A producer may select a canonical URL without tracking parameters or ordinary document anchors only when equivalence has been verified. Hash routes and meaningful fragments must be preserved.
3. Compute `source_id` as `sha256:` plus the lowercase hexadecimal SHA-256 digest of the ASCII bytes of the normalized `verified_url`. It is independent of the assignment, execution, retrieval timestamp and content version. If evidence for equivalence is missing, keep separately verified URLs separate. A later canonical URL change can yield a new ID. Consumers need verified evidence to link historical identities.
4. Store one row per `source_id` per catalog. Multiple observations of the same normalized URL resolve to that row. When several versions of one resource were observed in a single run, record the version actually represented by the row and note the additional observations in `limitations`. If different normalized URLs produce the same digest, reject the conflicting candidate, surface the collision and retain the evidence for review. Keep existing artifacts intact. Consumers comparing catalogs should compare the normalized URLs before treating equal hashes as the same source.
5. The pair `(execution_id, source_id)` identifies a discovery occurrence. `content_version` is either `null` or a typed value. Use `publisher-version` for a verified publisher release identifier or `sha256` for the lowercase hexadecimal digest of the exact retrieved content bytes before decoding or reserialization. Use `(source_id, kind, value)` as the version key. A missing version leaves equality unknown. Different evidence kinds cannot establish version equivalence by themselves. A distinct, independently addressable edition URL may have its own source identity.

## Dates and timestamps

Every source includes the four fields below. Use `null` where evidence is unavailable. The first three fields are calendar dates in `YYYY-MM-DD` form. Preserve the evidenced calendar date when a publisher provides a more precise datetime and use `null` for an incomplete date.

| Field | Meaning |
|---|---|
| `published_at` | Date the referenced document or release was published |
| `last_updated_at` | Date the document or release was revised |
| `content_effective_at` | Date the documented content, such as an exam outline or policy, takes effect |
| `retrieved_at` | Actual successful content retrieval instant within this execution |

An exam effective date belongs in `content_effective_at`. Each publication and revision date needs its own evidence. An `accessible` source requires a retrieval timestamp within the execution interval. The `blocked`, `unavailable`, `unverified`, `sign-in-required` and `paywalled` statuses require `retrieved_at: null`.

The final source row summarizes the evidence for that resource in the run. When any attempt successfully retrieves the content represented by the row, use `accessible` and the timestamp of that retrieval. Earlier or later failures remain in the attempt history where observed. If no attempt retrieves content, use the most recent conclusive access outcome for the verified resource. Equally timed conflicting outcomes without known ordering, inconclusive tool failures and identity-only observations yield `unverified` when no conclusive outcome can be selected. A successful search or identity check alone does not establish access to content.

Execution, retrieval and attempt timestamps use RFC 3339 with uppercase `T` and `Z`, an explicit UTC offset or `Z`, and up to six fractional digits. The validator compares instants across offsets. Leap seconds are outside this profile.

## Execution attempts

The required `attempts` array records observable tool calls within the execution. Each entry has an execution-scoped `attempt_id`, the actual tool's stable identifier or name in `tool`, an `operation` category (`search`, `verify-identity`, `retrieve` or `other`), `started_at`, `completed_at` and an `outcome` (`succeeded`, `failed` or `limited`). Use a portable tool identifier consisting of letters, digits, underscores, dots or hyphens, beginning with a letter or digit. The contract is independent of the runtime's tool inventory.

Attempt IDs are unique within the execution. Both timestamps must fall inside the inclusive execution interval, and completion must be at or after start. Supply `source_id` only when the attempt can be linked to a source row in this catalog. Failed searches and attempts without an established catalog source omit it. Failed or limited attempts require a controlled `issue_code`. Use `other` when an observed issue has no specific code.

The required `attempt_observability` field states the coverage of the history.

| Value | Meaning |
|---|---|
| `complete` | All in-scope tool calls were observable and recorded. An empty array indicates an observed run with zero tool calls. |
| `partial` | At least one call was recorded and some attempt evidence is missing. |
| `unavailable` | No valid attempt records could be observed. The array must be empty. |

Report the reason for incomplete observability in `limitations` using a sanitized summary. Include only observed tool identities, timestamps and outcomes. Omit a call that cannot be represented from observed fields and report the gap. Source observations may come from independently available evidence even when call telemetry is missing. The base validator checks shape, IDs, references and chronology. The v0.2.0 producer additionally checks complete histories against linked retrieval summaries and requires limitations for incomplete histories. Runtime verification must establish that the supplied evidence reflects real calls and accurately describes access.

Record only the defined attempt fields. Keep credentials, authentication tokens, private URLs, arguments, headers and raw tool responses out of the history and its limitations. The schema uses controlled issue codes and rejects extra attempt fields. Producers must also ensure that identifiers and any free-text catalog evidence are safe to store. The synthetic fixture illustrates the format and supplies no runtime evidence.

## Persistence

Use the authorized workspace root and the following workspace-relative path for each catalog.

```text
artifacts/research/assignment-{assignment_id}/{execution_id}.json
```

The path is derived from validated identifiers. The semantic validator requires the stored path to equal the derived path exactly. Preserve identifier spelling and treat any existing filesystem target, including a case alias, as a conflict. The runtime producer must use a trusted workspace root, open or create the directory chain without following symlinks or reparse points, and ensure the resolved parent stays inside the workspace. Directory access must guard against concurrent replacement where the platform allows it. Publish the validated UTF-8 JSON with an atomic no-replace operation so readers see a complete file and existing artifacts survive collisions or retries. Existing paths must never be replaced. If safe persistence is unavailable, report the limitation. The contract validator performs lexical path checks. The FIX-002 publisher adds descriptor-relative filesystem checks and read-back verification. The operator must supply an isolated, authorized workspace.

## Compatibility and dispatch

Read `schema_version` before interpreting an artifact. Register both v1.1.0 schemas by their `$id` in an offline Draft 2020-12 registry so catalog references resolve locally. Enable format assertions and apply the [semantic validator](validation.py) or its equivalent. Producers should supply the original assignment to `validate_catalog` to verify snapshot equality. A catalog alone can establish internal consistency.

| Version | Consumer behavior |
|---|---|
| `1.1.0` | Validate assignments and catalogs with their respective schemas. Apply semantic checks for snapshot consistency, defaults, paths, execution and attempt chronology, source identifiers and attempt references. |
| `1.0.0` | Read catalogs through the [legacy structural profile](source-catalog-1.0.0-read-profile.schema.json), derived from the documented Skill v0.1.0 shape. Keep legacy IDs scoped to their original catalog and preserve original field values and timestamps. |
| Missing or unrecognized | Report an unsupported version. |

The legacy profile covers the documented structure with optional extensions, nullable source URLs and legacy update dates that may be dates or timestamps. Actual historical artifacts were outside the test scope. The legacy `last_updated_at` could conflate publication and update dates. Original preferences, version, execution bounds and stable IDs may be unknown. Catalog readers must preserve missing information as unknown. In-place migration is forbidden. New runs produce new v1.1.0 artifacts. The former `execution_timestamp` is superseded by `started_at` and `completed_at` for new runs.

Schema and semantic checks establish conformance to the data contract. Confirming source evidence, technical correctness, effective permissions, real workspace persistence and recovery across sessions requires runtime verification.

## Contract tests

From the repository root, use Python 3.9+ and install the test dependencies in a local virtual environment.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r tests/contracts/requirements.txt
.venv/bin/python -m unittest discover -s tests/contracts -v
```

The dependency file pins `jsonschema` with the format extra for RFC 3339 and URI checking. The tests use `unittest` and synthetic fixtures. Validation and tests run offline once the dependencies are installed.
