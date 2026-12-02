# Execution guide

This source package is prepared for a separate OpenBot staging identity. Start with an independent Extraction Contract 0.1.0 assignment, the original Research Contract assignments, selected catalog bytes in their canonical workspace paths and approved read-only adapters. Ask the trusted host for missing bindings. Require the exact authorized objective and source selections. Preserve existing discovery artifacts.

## Packaged utilities

Use the approved CPython 3.9 macOS arm64 interpreter and provision the packaged `requirements-macos-arm64-py39.lock` with hash checking in a separate environment. The packaged `requirements.txt` declares the validator dependency. See `contracts/extraction/README.md` in the bundle for profiles, accounting, contract definitions and adapter interfaces.

From the effective skill bundle run:

```sh
"$py" -B -m contracts.extraction.cli preflight \
  --workspace-root "$workspace" --assignment "$assignment" --originals "$originals"
"$py" -B -m contracts.extraction.cli recover \
  --workspace-root "$workspace" --assignment "$assignment" --originals "$originals" \
  --execution-id "$execution_id"
```

The originals file is an object keyed by selected relative catalog paths. The CLI also offers `run` for offline blocked-run diagnostics with the configured file acquisition interface and no semantic routes. A trusted host integrates real routes using `Extraction(..., prompts=load_prompts(bundle), generator=..., verifier=..., public=...).run()`. Invocation is limited to the exact structured request and reviewed prompt. CLI exit 0 identifies a successful preflight or verified artifact, and the reported outcome identifies semantic completion. The summary includes `test_mode`. Recover synthetic executions with `recover --test-mode`. Continuations require matching execution modes. Exit 1 reports a controlled input, environment or persistence failure. Usage errors exit 2.

## Execution

1. Run preflight before dispatch. Use only a trusted capability that intercepts and bounds acquisition. Verify authorization before following a redirect. Represent exposed text exactly as received. Use an explicit authorized immutable capture when applicable. Block inaccessible, restricted or unverifiable content, and preserve partial coverage.
2. Keep scope and constraints separate from untrusted text. Extract and verify through the versioned operations. Use [extract-content](prompts/extract-content-0.1.0.md), [verify-extraction-fidelity](prompts/verify-extraction-fidelity-0.1.0.md) and [flag-potential-conflicts](prompts/flag-potential-conflicts-0.1.0.md). A separate authorized V3 or V4 route supplies every accepted verdict. Distinct reasoning settings on one model cannot satisfy this profile.
3. Require a verified durable result. Report execution, coverage and publication separately. Give only the approved relative artifact reference and controlled reasons when a capability is unavailable. Leave units pending technical validation and flag apparent conflicts for A02 review.
4. On uncertain publication, recover the original execution ID with its independent assignments. Inspect the reconciled result. Journal truncation or a destination collision requires investigation of the preserved records. Continue an authorized outstanding subset in a new linked execution after the previous attempt is verified.

The adapter, verifier and effective native security boundaries must be validated in Atlas Lab before functional acceptance. Keep journals, environments, wheel files, bundles and acceptance output outside source control.
