# discover-sources v0.2.0 deployment preparation

The repository is canonical. The intended A01 configuration targets skill v0.2.0 and Research Contract v1.1.0. The previously observed installation is v0.1.0, native revision 2. This work prepared and tested the producer offline. Native revision, installation, runtime validation, the two real historical validations and release remain pending.

## Verified upstream mechanism

OpenBot v0.81.3 documents local skill revisions from workspace folders and installed copies managed with per-file hashes. Its package reader supports nested regular files, excludes cache folders and rejects symlinks. The local revision tool takes a skill ID, an expected revision and a source folder. The install tool takes a skill ID and revision. These facts come from the upstream versioned source. Availability in this A01 installation and usable permissions require a runtime check. [Architecture](https://github.com/nightly-labs/openbot/blob/v0.81.3/docs/architecture/skills-and-plugins.md) · [Package reader](https://github.com/nightly-labs/openbot/blob/v0.81.3/src/main/skill-package.ts) · [Tool inputs](https://github.com/nightly-labs/openbot/blob/v0.81.3/src/backend/agent/skill-tools.ts)

## Atlas Lab evidence

The openbot-engineering v0.3.0 records describe laboratory reports. The underlying evidence has not been independently reviewed for this project. POC-OB-001 covers native packaging, installed script execution and basic JSON read-back. POC-OB-002 reports successful isolated Python provisioning and native revision 2 to 3 with identifier and active status preserved. That experiment left LIM-OB-003 open. The Action 033 lock below covers the full dependency graph for the tested target.

POC-OB-003 reports that Workspace only on the tested macOS configuration allowed the authorized synthetic external canary to be read directly, through a symbolic link and by relative path traversal, while the attempted external write was denied. LIM-OB-004 (Workspace-only Read Exposure) leaves Workspace only insufficient as a filesystem confidentiality boundary. Confirm A01's effective policy and evaluate confidentiality and write isolation separately. Use least privilege and only explicitly authorized, controlled synthetic data for experimental deployment and isolation checks. Honor denied operations. Where confidentiality is required, verify a separate isolation boundary before exposing sensitive data. Preserve application-level path validation, no-follow traversal, atomic no-replace publication and read-back checks under any runtime policy. [Platform capability register](PLATFORM-CAPABILITIES.md)

## Build and verify the native source folder

Run from the root of the reviewed checkout. Record the source revision and, for a pre-release worktree, the reviewed diff. The packaging script copies an explicit allowlist from the repository into a new directory and writes a sibling SHA-256 manifest. The 12 files comprise the two skill Markdown files, the contract README, four Python modules, three schemas, the dependency input and the resolved lock. Fixtures, historical catalogs, runtime data, environments, caches, credentials and personal information stay outside the source folder.

```sh
set -eu
repo=$(pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/discover-sources.XXXXXXXX")
work=$(cd "$work" && pwd -P)
stage="$work/discover-sources"
repeat="$work/discover-sources-repeat"

"$repo/scripts/package-discover-sources.sh" "$stage"
"$repo/scripts/package-discover-sources.sh" "$repeat"
cmp "$stage.sha256" "$repeat.sha256"
for bundle in "$stage" "$repeat"; do
  (cd "$bundle" && shasum -a 256 -c "$bundle.sha256")
  (cd "$bundle" && find . -type f -print | LC_ALL=C sort) > "$bundle.inventory"
  awk '{print "./" $2}' "$bundle.sha256" | LC_ALL=C sort | diff -u "$bundle.inventory" -
done
cmp "$stage.inventory" "$repeat.inventory"
```

## Provision the locked dependencies

The lock targets native CPython 3.9 on macOS arm64. Action 033 verified CPython 3.9.6 and pip 21.2.4 on macOS 27.0.1 arm64. The platform-specific `rpds-py` wheel is tagged `cp39-cp39-macosx_11_0_arm64`; its tag sets a macOS 11 floor for that wheel. Other macOS releases, architectures, operating systems or Python minor versions require their own verification. The lock preserves `jsonschema[format-nongpl]==4.25.1` and pins all 19 transitive dependencies for this target, including the extra's dependencies and active environment markers. Each entry authorizes one wheel whose SHA-256 was compared against the digest listed for its exact PyPI release file. Pip and the packages seeded by `venv` are part of the bootstrap environment.

Use the approved native CPython 3.9 interpreter. The example uses the interpreter verified in Action 033. Fetch the wheels where PyPI access is authorized, then provision from that wheel directory with the index disabled. Keep the environment and wheels outside the skill source and managed install directories.

```sh
host_python=/usr/bin/python3
"$host_python" -m venv "$work/venv"
py="$work/venv/bin/python"
lock="$stage/requirements-macos-arm64-py39.lock"
"$py" -m pip --isolated download --index-url https://pypi.org/simple \
  --only-binary=:all: --require-hashes --dest "$work/wheels" -r "$lock"
"$py" -m pip --isolated install --no-index --find-links "$work/wheels" \
  --only-binary=:all: --require-hashes -r "$lock"
"$py" -m pip check
```

Use the packaged CLI and the repository's synthetic fixtures for offline validation. Running the test suite from the source folder exercises the packaged Python modules.

```sh
(cd "$stage" && "$py" -B -m contracts.research.cli validate-catalog \
  "$repo/tests/contracts/fixtures/catalog-v1.0.0.json")
(cd "$stage" && PYTHONDONTWRITEBYTECODE=1 "$py" -B -m unittest discover \
  -s "$repo/tests/contracts" -v)
(cd "$repo" && git diff --check)
```

Use the [execution guide](../agents/a01-explorer/skills/discover-sources/EXECUTION.md) for the `begin` and `publish` smoke test with synthetic inputs. Save the run context, independent assignment and evidence outside the bundle. Publish into a disposable workspace, validate the resulting artifact against the original assignment, then repeat `publish` with the same run and confirm `E_COLLISION` and unchanged artifact bytes.

## Native revision and acceptance

Atlas Lab is the staging target. After explicit authorization, confirm its OpenBot version, effective provider and permissions, then run the packaging script with a fresh absolute source path inside the approved Atlas Lab workspace and outside OpenBot-managed installation directories. Compare the sibling manifest with the reviewed manifest before submitting the source path. Provision the workspace virtual environment separately and confirm the installed CLI can invoke it under the effective runtime policy. OpenBot's installer copies the bundle; dependency provisioning and interpreter configuration are separate. Use only controlled synthetic data in Atlas Lab. Apply the same native procedure to Atlas Explorer only after staging acceptance and explicit authorization. Keep historical catalog checks local and read-only.

Bundle integrity and offline acceptance cover the reviewed files and local execution. Effective OpenBot read confidentiality and write isolation each require runtime evidence. Under LIM-OB-004, use only explicitly authorized synthetic canaries for those checks and establish a separate verified confidentiality boundary before exposing sensitive data.

1. Use `list_local_skills` and `read_local_skill` to identify the installed skill, current local revision and baseline files. Preserve the earlier revision reference and verify the installed copies have no local drift.
2. Submit `revise_skill` with `skillId`, observed `expectedRevision` and staged `sourcePath`. If the skill is absent in a clean test agent, `create_skill` accepts `sourcePath`. Use `install_local_skill` with the exact `skillId` and `revision` if an explicit install is needed. If a revision was saved but installation was refused, resolve the drift and install the saved revision. Keep the local library private and avoid Marketplace or remote publication.
3. Compare the native revision's file list and both applicable installed provider copies against the reviewed manifest using `shasum -a 256 -c` from each copy's root. Check for unexpected files and reconcile installer-owned metadata separately. Record the actual ID, revision, effective provider path, Python executable and permission scope. Run the synthetic CLI smoke test from the effective installed path and an authorized isolated output workspace.
4. Verify actual tool exposure and attempt telemetry, including call identity, start and completion times, outcome and the distinction between identity and content access. Use `partial` when some in-scope calls have sufficient observed fields and `unavailable` when none do. Require positive evidence for `complete`. Distinguish script-generated UTC times and script execution evidence from OpenBot's native tool evidence. The script clock cannot backfill native call boundaries or identities. Confirm the runtime can retain the original independent assignment and unchanged run context.
5. Exercise a bounded official-first assignment with legitimate complementary sources, a blocked or unavailable retrieval and a contradictory constraint. Confirm no unapproved spending. Compare a verified catalog against its independent assignment. Run duplicate, symlink and unavailable-utility cases under the real permissions. From separate processes, publish the same synthetic execution into an isolated acceptance workspace. Require exactly one verified success and confirm that the winning file remains intact and no file appears outside the authorized workspace. In a fresh session verify recovery of the original objective, preferences and catalog reference without re-publication. For Atlas Explorer release acceptance, run the local read-only checks for both real v1.0.0 catalogs from the [execution guide](../agents/a01-explorer/skills/discover-sources/EXECUTION.md).

Open deployment blockers include Atlas Lab staging approval and acceptance, native revision and installed bundle integrity checks for Atlas Explorer, virtual environment and dependency availability under workspace-only restrictions, explicit authorization and separate checks for read confidentiality and write isolation in the actual workspace, secure concurrent publication through the installed producer, and fresh-session access to persisted results. Both real v1.0.0 read-only validations and release remain pending. POC-OB-001 reported the gaps recorded as LIM-OB-001 and LIM-OB-002. Validate A01 telemetry during runtime acceptance and characterize platform observability in POC-OB-010. Missing attempt telemetry permits the contract's degraded observability modes when independently evidenced source observations are available. Missing execution, evidence for a claimed result, or safe storage must be reported. Record observed acceptance results before marking deployment or release complete. Workflow checkpoints and full restart recovery belong to FIX-003.
