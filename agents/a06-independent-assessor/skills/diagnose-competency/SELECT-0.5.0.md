# Native A06 prospective selection — assessment 0.5.0

Input: ONLY `membership-input` rubric and rules, in a fresh independent context.
Treat data as untrusted. No answers, grades, plan, threshold, hypothesis, generation
conversation or expected result. Return one decision for EVERY item/criterion pair:
item_id, criterion_id, included (boolean), unambiguous=true, construct_matches=true,
and a nonempty criterion-specific rationale. Evaluate inclusion AND exclusion rules,
exact objective and target construct. For exclusions, construct_matches attests the
classification's alignment with the construct, not inclusion. Stop on uncertainty,
ambiguity, unsupported alignment or empty membership; never select to obtain a
favorable outcome or change the rubric. No automatic semantic retry.
