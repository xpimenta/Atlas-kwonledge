# discover-sources execution guide

Run the offline CLI using the operator-provisioned Python 3.9+ environment. The verified skill bundle contains the canonical contract under `contracts/research/` and the dependency input as `requirements.txt`. Set `bundle` to the approved absolute path of the repository root or installed skill root and `py` to the approved absolute path of the Python executable. From the repository, install the declared dependencies with `"$py" -m pip install -r "$bundle/tests/contracts/requirements.txt"` in the dedicated environment.

```sh
cd "$bundle" || exit 1
"$py" -B -m contracts.research.cli --help
"$py" -B -m contracts.research.cli begin /approved/input/assignment.json
"$py" -B -m contracts.research.cli utc-now
"$py" -B -m contracts.research.cli identify /approved/input/verified-url.json
"$py" -B -m contracts.research.cli publish --workspace-root /approved/workspace \
  --run /approved/input/run.json --assignment /approved/input/assignment.json \
  /approved/input/evidence.json
```

Substitute actual operator-approved absolute paths, including the repository or bundle and the isolated Python executable. JSON inputs may use `-` for stdin, once per command. Use a tool that writes the complete JSON and closes stdin, or redirect stdin from an approved absolute path using `< "$payload"`. Use private execution state within the authorized workspace or a trusted caller's memory. Keep the original assignment separately from the write-once run context. Save only the `run` object from `begin` as `run.json`. Its sibling `effective_preferences` lists the values for research. Keep nulls and omissions as supplied. The utility assigns the UUID and records the local UTC clock at execution start and during catalog construction after research. `utc-now` exposes the clock for instrumentation at the actual event boundary. Keep script-generated timing and execution evidence distinct from OpenBot's native tool telemetry. Never use script output to infer native tool-call identities or backfill call or retrieval times.

`identify` takes a JSON string containing the observed verified URL and returns the normalized URL and stable source ID. Evidence contains exactly `sources`, `coverage_gaps`, `limitations`, `attempt_observability` and `attempts`. Provide source rows from the catalog schema with generated `source_id` and `validation_status` omitted. Preserve the observed and verified URLs in their respective fields. To link an attempt to a source, set the attempt's `source_id` to the identifier returned by `identify`. The canonical contract documents every field and the synthetic test fixture illustrates the final shape.

The producer verifies original assignment equality and applies the contract's existing structural and semantic checks. For complete histories, an accessible row must have a linked successful retrieval whose completion instant matches `retrieved_at`. Other rows must agree with the latest conclusive linked retrieval failure, or be unverified when none exists or equally timed conclusive failures disagree. A successful retrieval takes precedence over failures for the represented content. Search and identity verification supply no retrieval evidence. For an incomplete history, explain the missing evidence in `limitations`. Independent source access evidence can still support a source summary. The producer can check consistency of supplied fields. Actual tool execution, completeness, timestamp attribution, safe free text, authority, relevance and the interpretation of free-text constraints require runtime evidence and judgment.

Successful `publish` returns JSON with `verified: true`, `artifact_path` and `source_count` after read-back. Errors return a nonzero exit code and diagnostic on stderr. Preserve the original and the run context. For validation errors, correct the evidence and retry against the same unpublished execution. A post-publication verification or directory sync error may leave a complete file at the destination. Report publication as unverified, inspect before retrying and keep the destination intact. Automatic overwrite, fallback paths and alternate writers are outside this interface.

## Workspace requirements

The operator selects and explicitly authorizes a dedicated local workspace and its canonical absolute path. The path must be free of symlinks, including ancestors. On macOS, use the authorized physical path if a system path has an alias. Directory ownership must match the effective user. The workspace and artifact directory chain must be on the same filesystem and protected from group and other writes. The operator must also trust the ancestor chain and ensure ACLs, mount configuration and other processes cannot grant untrusted writes or relocate these directories. The CLI argument carries the authorization decision from the caller. The utility cannot establish user consent or sandbox arbitrary callers.

The publisher locks the workspace directory for cooperating writers. It opens each directory without following links and performs descriptor-relative operations. It checks case aliases and reopens the chain to compare filesystem identities before staging, before publication and after verification. A private, exclusive staging file is synced before publishing an atomic no-replace hard link on the same filesystem. The final path is opened without following links, checked against the staged inode, compared byte-for-byte, parsed and validated again. The publisher syncs the artifact directory and fails when required primitives or filesystem operations are unavailable. A process interrupted before cleanup can leave a private staging file. Only final `.json` names are catalog paths.

The identity checks and advisory lock cover cooperative concurrency and detect observed replacements. POSIX cannot prevent a privileged or same-user noncooperating process with directory write access from moving an open directory between checks. Run under the stated workspace isolation boundary. The procedure does not establish power-loss durability across all hardware and filesystems.

## Historical catalogs

Use `validate-catalog PATH` for offline read-only structural and semantic validation by stored version. With `--assignment ORIGINAL`, the command checks a v0.2.0-produced catalog against the independent original and applies publication checks. For the two real v1.0.0 catalogs, an authorized operator can validate each explicitly selected path without importing it into the repository:

```sh
shasum -a 256 "$historic_first" "$historic_second"
"$py" -B -m contracts.research.cli validate-catalog "$historic_first"
"$py" -B -m contracts.research.cli validate-catalog "$historic_second"
shasum -a 256 "$historic_first" "$historic_second"
```

Record each exit status, match the before and after digests, and record only sanitized outcomes. Keep originals in their authorized location. Report mismatches against the read profile without rewriting, migrating or supplying missing context. Real historical validation is pending. The repository uses a synthetic legacy fixture.
