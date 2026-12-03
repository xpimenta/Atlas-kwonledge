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
