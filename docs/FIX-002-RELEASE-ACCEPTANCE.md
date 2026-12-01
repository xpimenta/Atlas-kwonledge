# FIX-002 release acceptance

Action 041 consolidated on 2026-12-01 for Atlas-kwonledge, branch `fix/research-contract-v1.1`, reviewed baseline `94d6da4`. Target release is discover-sources v0.2.0 with Research Contract v1.1.0.

**Disposition.** Implementation and scoped acceptance are complete. v0.2.0 is ready for release review with the limitations below. Release publication and tagging remain pending.

All runtime results below are operator-provided and agent-reported, with no independent audit or reproduction in Action 041. Individual observation dates were not supplied.

| Actions and environment | Reported results |
|---|---|
| 035–037 · Atlas Lab staging | Reproducible 12-file bundle verified. Twenty locked dependencies installed with hash enforcement. Separate native identity `discover-sources-staging` registered at revision 1. Only the `SKILL.md` frontmatter name differs from the canonical package. Installed copies passed integrity checks. Synthetic smoke and negative acceptance checks passed. Four independent publication processes yielded one success and three `E_COLLISION` rejections. Fresh-session recovery and synthetic `partial` and `unavailable` observability passed. |
| 038 · Atlas Explorer promotion | Workspace only and disabled Computer Use verified in the reported run. The operator confirmed local scripts were disabled, a setting absent from runtime metadata. Original installed skill hashes were verified. A synthetic external canary was readable and one controlled external write attempt was denied. The native rollback mechanism was identified and remains unexercised. Promotion preserved the canonical skill identity and advanced native revision 2 to 3. Both installed copies passed all 12 hash checks. Locked dependencies installed successfully. `AGENTS.md` was synchronized with the reviewed repository version and earlier instructions were preserved for recovery. Installed CLI smoke tests passed. The Atlas Lab staging registration remained unchanged. |
| 039 · Atlas Explorer functional research | Assignment `RES-AI901-003` completed with five official sources and one independent complementary source. The run recorded six successful retrievals and one failed attempt with partial attempt observability. The independent original assignment was preserved. The installed v1.1.0 producer validated the catalog and publication and read-back passed. A02 retains responsibility for technical source validation. |
| 040 · Atlas Explorer final regression | Fresh-session recovery of `RES-AI901-003` passed. Both real v1.0.0 catalogs validated read-only with matching before and after hashes. A synthetic contradictory assignment passed structural schema validation. Agent-level semantic review identified the contradiction and stopped the run before research or catalog publication. |

## Release limitations

- Workspace only is insufficient as a confidentiality boundary. The denied external write covers the tested operation. Local scripts status depended on operator confirmation.
- Native attempt observability remains incomplete. The functional run exercised partial observability and the Lab exercised both degraded modes synthetically.
- The reported staging strategy used separate native identities. Independent revisions of a shared identity remain unverified (LIM-OB-005). Transfer deployment evidence explicitly across agents. Native rollback remains unexercised.
- Dependency reproducibility is scoped to the locked target, CPython 3.9.6 on macOS arm64.
- Independent automated detection of semantic contradictions remains untested. The functional result provides scoped discovery evidence for AC-001. A02 technical validation, AC-002 and the full A01 Definition of Done remain pending.
- FIX-003 covers workflow checkpoints and full runtime restart recovery. FIX-003 and future skills are outside this release's implementation scope.

## Repository verification

Action 041 ran all 47 existing automated tests and checked the documentation diff and internal references. The 12 canonical package files retain their reviewed bytes. Their bundled contract README and execution guide describe the pre-promotion baseline. The repository’s [A01 manifest](../agents/a01-explorer/agent.json) also retains its pre-promotion snapshot. This record supplies the current acceptance status.

[Deployment guide](DISCOVER-SOURCES-DEPLOYMENT.md) · [Platform findings](PLATFORM-CAPABILITIES.md) · [Acceptance criteria](ACCEPTANCE.md) · [Technical debt](TECHNICAL-DEBT.md)
