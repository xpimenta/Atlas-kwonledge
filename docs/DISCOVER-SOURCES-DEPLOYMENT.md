# discover-sources v0.2.0 deployment preparation

The repository is canonical. The intended A01 configuration targets skill v0.2.0 and Research Contract v1.1.0. The previously observed installation is v0.1.0, native revision 2. This work prepared and tested the producer offline. Native revision, installation, runtime validation, the two real historical validations and release remain pending.

## Verified upstream mechanism

OpenBot v0.81.3 documents local skill revisions from workspace folders and installed copies managed with per-file hashes. Its package reader supports nested regular files, excludes cache folders and rejects symlinks. The local revision tool takes a skill ID, an expected revision and a source folder. The install tool takes a skill ID and revision. These facts come from the upstream versioned source. Availability in this A01 installation and usable permissions require a runtime check. [Architecture](https://github.com/nightly-labs/openbot/blob/v0.81.3/docs/architecture/skills-and-plugins.md) · [Package reader](https://github.com/nightly-labs/openbot/blob/v0.81.3/src/main/skill-package.ts) · [Tool inputs](https://github.com/nightly-labs/openbot/blob/v0.81.3/src/backend/agent/skill-tools.ts)

## Atlas Lab evidence — POC-OB-001

The isolated Atlas Lab report supports the native packaging route, installed script execution and basic JSON read-back. The full findings and their evidence status are recorded in the platform register. POC-OB-002 through POC-OB-004 remain open for isolated dependencies and native revision, effective filesystem permissions, secure concurrent publication and fresh-session recovery. [Platform capability register](PLATFORM-CAPABILITIES.md)

## Build and verify the native source folder

From the reviewed repository checkout, set `stage` to a new absolute path for the source folder. Use a disposable location for offline checks. For an authorized native operation, choose a location inside A01's approved workspace that is outside OpenBot-managed installation directories.

```sh
set -eu
mkdir -m 700 "$stage"
mkdir -p "$stage/contracts/research"
cp agents/a01-explorer/skills/discover-sources/{SKILL,EXECUTION}.md "$stage/"
cp contracts/research/{README.md,cli.py,execution.py,persistence.py,validation.py,*.schema.json} \
  "$stage/contracts/research/"
cp tests/contracts/requirements.txt "$stage/requirements.txt"
(cd "$stage" && find . -type f -print | LC_ALL=C sort | xargs shasum -a 256) > "$stage.sha256"
(cd "$stage" && shasum -a 256 -c "$stage.sha256")
```

Use a shell with brace expansion, such as zsh or bash. Keep the manifest outside the packaged folder. Record the repository revision and reviewed diff (for pre-release staging), or the reviewed source revision once recorded in Git. For each restage, compare the generated manifest against the reviewed manifest. The source folder consists of the two skill Markdown files, the contract README, four Python modules, three schemas and the dependency input. Exclude runtime data, tests, environments, credentials and historical artifacts.

Prefer a dedicated virtual environment created with the approved host Python 3.9+ interpreter. Verify that `venv` creation, dependency provisioning and invocation of its Python from the installed skill all work under A01's effective policy. The POC reported successful invocation of system Python 3.9.6. The virtual environment remains an A01 acceptance check. Install the pinned `jsonschema[format-nongpl]` dependency from the staged requirements and record Python and resolved dependency versions. For repeat deployment, retain the approved resolved versions and hashes of the corresponding wheels in the operator's installation record. OpenBot's skill installer copies the bundle. Dependency provisioning and interpreter configuration are separate. If the approved interpreter cannot import both dependencies and load all three schemas, report deployment blocked and preserve the deterministic validation path. From the staged folder run the CLI with the provisioned interpreter and `-B` and validate the synthetic v1.0.0 fixture at its absolute repository path. From the repository root run `python -m unittest discover -s tests/contracts -v` in the same environment.

## Native revision and acceptance

Only execute after approval to change A01's runtime.

1. Use `list_local_skills` and `read_local_skill` to identify the installed skill, current local revision and baseline files. Preserve the earlier revision reference and verify the installed copies have no local drift.
2. Submit `revise_skill` with `skillId`, observed `expectedRevision` and staged `sourcePath`. If the skill is absent in a clean test agent, `create_skill` accepts `sourcePath`. Use `install_local_skill` with the exact `skillId` and `revision` if an explicit install is needed. If a revision was saved but installation was refused, resolve the drift and install the saved revision. Keep the local library private and avoid Marketplace or remote publication.
3. Compare the native revision's file list and both applicable installed provider copies against the reviewed manifest using `shasum -a 256 -c` from each copy's root. Check for unexpected files and reconcile installer-owned metadata separately. Record the actual ID, revision, effective provider path, Python executable and permission scope. Run the synthetic CLI smoke test from the effective installed path and an authorized isolated output workspace.
4. Verify actual tool exposure and attempt telemetry, including call identity, start and completion times, outcome and the distinction between identity and content access. Use `partial` when some in-scope calls have sufficient observed fields and `unavailable` when none do. Require positive evidence for `complete`. Distinguish script-generated UTC times and script execution evidence from OpenBot's native tool evidence. The script clock cannot backfill native call boundaries or identities. Confirm the runtime can retain the original independent assignment and unchanged run context.
5. Exercise a bounded official-first assignment with legitimate complementary sources, a blocked or unavailable retrieval and a contradictory constraint. Confirm no unapproved spending. Compare a verified catalog against its independent assignment. Run duplicate, symlink and unavailable-utility cases under the real permissions. From separate processes, publish the same synthetic execution into an isolated acceptance workspace. Require exactly one verified success and confirm that the winning file remains intact and no file appears outside the authorized workspace. In a fresh session verify recovery of the original objective, preferences and catalog reference without re-publication. Run the local read-only checks for both real v1.0.0 catalogs from the [execution guide](../agents/a01-explorer/skills/discover-sources/EXECUTION.md).

Open deployment blockers include native revision and bundle integrity checks for A01, virtual environment and dependency availability under workspace-only restrictions, authorization and filesystem isolation for the actual workspace, secure concurrent publication through the installed producer, and fresh-session access to persisted results. POC-OB-001 reported the gaps recorded as LIM-OB-001 and LIM-OB-002. Validate A01 telemetry during runtime acceptance and characterize platform observability in POC-OB-010. Missing attempt telemetry permits the contract's degraded observability modes when independently evidenced source observations are available. Missing execution, evidence for a claimed result, or safe storage must be reported. Record observed acceptance results before marking deployment or release complete. Workflow checkpoints and full restart recovery belong to FIX-003.
