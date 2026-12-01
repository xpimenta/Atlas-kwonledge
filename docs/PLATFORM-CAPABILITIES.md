# OpenBot platform capabilities

## Evidence and scope

The Atlas Lab supplied reports from isolated OpenBot experiments. POC-OB-002 and POC-OB-003 are summarized from the experiment records and capability references in openbot-engineering v0.2.0. The reports did not supply separate observation dates for these experiments. The observations below carry the status **experimentally reported**. The report's underlying files, hashes, tool traces and runtime state have not been independently reviewed for this record. Public OpenBot v0.81.3 source was reviewed separately for the documented native package and revision mechanisms. That review establishes upstream behavior described in the source. It does not verify results from the Lab or the effective configuration of the Explorer. [Versioned architecture](https://github.com/nightly-labs/openbot/blob/v0.81.3/docs/architecture/skills-and-plugins.md) · [Versioned tool definitions](https://github.com/nightly-labs/openbot/blob/v0.81.3/src/backend/agent/skill-tools.ts)

## POC-OB-001 — Native skills and scripts

| Capability | Experimentally reported result |
|---|---|
| Native packaging | A skill containing multiple files and nested directories was registered. Native revision 2 was observed. |
| Installed copies | Supporting files appeared under both `.agents/skills` and `.claude/skills`. SHA-256 hashes matched across the installed copies. |
| Script execution | Python scripts executed successfully from an installed skill with the host's system Python 3.9.6. |
| JSON persistence | An artifact was written and read back. A simple collision rejected overwriting the existing artifact. |
| Default Python environment | `jsonschema` and `referencing` were absent. |
| Native tool observability | Native tool-call identifiers and precise call start and completion times were unavailable in the observed telemetry. |

Effective filesystem isolation and secure concurrent publication through OpenBot remain unverified. The simple collision check establishes only the reported behavior for that case. A01 virtual environment access and deployment of the reviewed FIX-002 bundle remain open.

## LIM-OB-001 — Python dependency management

The reported system Python could execute scripts, but lacked the dependencies required by the deterministic contract validator. Prefer an isolated Python virtual environment with the repository's pinned dependency input. POC-OB-002 reports successful isolated provisioning in Atlas Lab. A01 acceptance still requires environment creation, imports of `jsonschema` and `referencing`, loading of all three schemas and execution of the installed CLI under the intended permissions. If those checks fail, deployment remains blocked until the approved interpreter can run the existing validator. [Deployment guide](DISCOVER-SOURCES-DEPLOYMENT.md)

## LIM-OB-002 — Limited native observability

The Lab did not observe native call identifiers or precise call timestamps. Script-generated execution timestamps describe script-observed events. Native attempt records require actual attributable tool identity, timing and outcome. Record only calls for which those fields can be observed. Use `partial` when some attempts can be recorded, `unavailable` when none can, and `complete` only with evidence of full coverage. Explain incomplete coverage in sanitized limitations. Confirm supported telemetry in POC-OB-010. [Research Contract](../contracts/research/README.md)

## POC-OB-002 — Isolated dependencies and native skill revision

Atlas Lab reported successful installation of `jsonschema[format-nongpl]==4.25.1` in a workspace virtual environment, a successful `pip check` and execution of the installed probe with validation and artifact read-back. The native skill advanced from revision 2 to 3 while retaining its identifier and active status. These results cover the Lab probe and its configuration. Accept the reviewed FIX-002 bundle separately on A01 by checking the interpreter, native revision, installed hashes and synthetic smoke tests.

**LIM-OB-003 — Dependency reproducibility.** The direct pin and successful dependency check leave transitive versions and hashes incompletely specified. For reproducible provisioning, resolve the full dependency graph for the target, verify distribution hashes and rebuild in a clean environment.

## POC-OB-003 — Workspace-only filesystem access

Atlas Lab reported that, on macOS with **Workspace only** selected and Seatbelt reported, the authorized synthetic external canary was readable through direct access, a symbolic link and relative path traversal. The external write attempt was denied. These observations apply to the tested fixture, paths and configuration. The exact runtime version was not independently verified.

**LIM-OB-004 — Workspace-only Read Exposure.** Assess filesystem confidentiality separately from write isolation. The reported denial covers one external write attempt, while the successful reads demonstrate that Workspace only is insufficient as a confidentiality boundary. Confirm effective settings on A01 and use explicitly authorized synthetic canaries, least privilege and controlled data in experimental deployments. Preserve application-level path validation and secure persistence regardless of runtime policy. If the deployment requires filesystem confidentiality, independently establish and verify a boundary that enforces it. [Deployment guide](DISCOVER-SOURCES-DEPLOYMENT.md)

## Experimental roadmap

| Experiment | Status | Evidence to collect |
|---|---|---|
| POC-OB-001 — Native skills and scripts | Experimentally reported | Registration, native revision, installed copies, hashes, Python invocation and basic artifact I/O. |
| POC-OB-002 — Isolated dependencies and native skill revision | Experimentally reported | A01 clean provisioning, resolved dependency hashes, schema availability, native revision and installed hashes of the reviewed bundle. |
| POC-OB-003 — Filesystem isolation and permissions | Experimentally reported | Revalidate read confidentiality and write isolation separately under A01 settings with authorized synthetic canaries. |
| POC-OB-004 — Persistence and session recovery | Planned | Read-back, concurrent no-replace publication through the installed producer and recovery in a fresh session. |
| POC-OB-005 — Inter-agent communication | Planned | Authorized delivery, acknowledgement and handling of failed delivery. |
| POC-OB-006 — Shared workspace and artifact transfer | Planned | Approved shared access, integrity and artifact provenance across agents. |
| POC-OB-007 — Workflows and delegation | Planned | Delegation boundaries, prevention of duplicate effects and failure handling. |
| POC-OB-008 — Routines and proactivity | Planned | Authorized triggers, schedules and visible outcomes. |
| POC-OB-009 — Tables | Planned | Native table availability, supported operations and access boundaries. |
| POC-OB-010 — Observability and context engineering | Planned | Native and script evidence boundaries, available attempt fields and context behavior across sessions. |
