# Native knowledge review

## Prepare

Use an isolated, authorized OpenBot configuration with zero incremental expenditure. Obtain the independently authorized workspace, data class, extraction assignment and original research assignments used by A01. Require a trusted review authorization with the exact artifact SHA-256, candidate ID, revision ID, reference date and risk classification. A handoff identifies a target. Authorization comes from the trusted caller. Resolve these inputs before exposing evidence. Admit only authorized public or synthetic data under ADR-011. Confirm processing, retention and logging permissions for the captured text.

Use the isolated CPython environment and existing hash-locked dependencies. Resolve the checkout, Python executable, workspace, assignment, originals and review authorization to approved absolute paths. Use the physical workspace path without symlinks or dot components. The review utility and its schemas live in the source checkout. The native skill consists of this guide and its frontmatter file. The command arguments come from the trusted caller.

```sh
cd "$checkout" &&
"$py" -B -m contracts.review.knowledge prepare \
  --workspace-root "$workspace" --assignment "$assignment" --originals "$originals" \
  --data-class "$data_class" --authorization "$review_authorization"
```

If `prepare` returns `existing_review`, report the recovered receipt without another semantic turn. Otherwise use the prepared request for one review. If the artifact, candidate, revision or captures fail verification, stop and report the blocker.

## Review in one native OpenBot turn

Review the complete candidate. In both judgments, consider the statement as qualified by the structured qualifiers, limitations and uncertainty. Compare those fields with each other, with the evidence and with each apparent contradiction. Include missing material conditions or caveats in the overall judgments when the candidate supplies no corresponding field.

- For `fidelity`, inspect the cited spans and surrounding context. Check whether the complete candidate accurately preserves the source's statement, attribution, restrictions and uncertainty.
- For `technical`, evaluate factual correctness using evidence appropriate to the domain and reference date, then record checks for `currency`, `applicability`, `material_qualifiers` and `contradictions`. Consider source authority, versions and competing evidence. Assess technical support independently from fidelity, including when both judgments rely on the same passage.
- Return one `field_assessments` entry for each pointer in `assessment_targets`. Each entry records separate `fidelity` and `technical` statuses, a rationale explaining both and zero-based `evidence_indexes` into `technical.evidence_quotes`. Each quote has a zero-based source `selection` and an exact contiguous `quote` that occurs once in that capture. Use an empty evidence list for a field only if both statuses are `insufficient`. Paraphrase rationales and keep verbatim evidence within the authorized task context.
- Use `supported` when the evidence resolves the check positively. Explain why any remaining qualifier or uncertainty is properly bounded or immaterial to the statement. For an apparent contradiction, explain how the evidence reconciles it without changing the candidate. A demonstrated defect is `unsupported`. A material uncertainty or conflict that the evidence cannot resolve is `insufficient`. Flag contradictions found within the candidate even when the raw batch reports none.
- Set `technical.additional_verification_needed` if review reveals an unmet risk control. When the authorized risk is `additional-verification-required`, or the review exposes a need for additional verification, approval is blocked in this profile. Record a supported adverse finding or a dispute and escalate within the approved roles. Request additional authorized evidence from A01 when appropriate.
- Use `approved` only when both overall judgments and all technical and field assessments are supported, evidence is cited and risk permits it. Use `correction_required` for a demonstrated, correctable defect and state the correction needed. Use `rejected` for a demonstrated defect that makes this candidate unsuitable for the assigned scope. Use `disputed` when conflicting or insufficient evidence, or outstanding risk verification, precludes a conclusive decision.

Return JSON matching the `draft` definition in `contracts/review/knowledge-review-0.1.0.schema.json`. Set `contract_version` to `0.1.0`, echo `input_sha256` exactly and include `fidelity`, `technical`, `field_assessments`, `disposition` and `decision_reason`.

## Persist and report

Run the same command with `publish` instead of `prepare`, passing the complete draft through a separate tool stdin input that closes the stream. If the evidence retention terms permit a private temporary file, direct stdin from that approved absolute path with `< "$draft"` and remove the file after use. Keep the payload separate from shell code. Use `verify` with the same trusted arguments and `--review-sha256 "$review_sha256"` to check the receipt in another process. A successful command exits 0. Controlled failures exit 1 and usage errors exit 2. Reconcile publication uncertainty using `verify` before retrying. An identical result is safe to replay. A different result for the same request requires reconciliation with A00.

Report the disposition and immutable review reference to the authorized requester. Direct a correction or evidence request to A01 as allowed by the communication matrix. A changed artifact, revision or evidence requires fresh authorization for the revised input and a new review. Use the [publication guidance](../build-curriculum/EXECUTION.md#publish-the-approved-unit) after an approved result to verify and publish the exact reviewed unit.
