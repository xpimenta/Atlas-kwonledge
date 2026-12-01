# Technical debt — A01

Status as of 2026-12-01. FIX-001 and the FIX-002 producer are implemented and tested offline. Native deployment, runtime acceptance, real historical validation and release remain open.

| ID | Problema | Prioridade | Estado | Entrega |
|---|---|---|---|---|
| CR-001 | Destino de artefatos indefinido na Skill | Alta | Atomic no-replace publisher and read-back tested locally. Effective workspace permissions and runtime persistence pending | FIX-001/002 |
| CR-002 | Ausência de JSON Schema formal | Média | Draft 2020-12 schemas and offline tests implemented | FIX-001 |
| CR-003 / CR-009 | Identidade de fonte instável entre execuções | Média | Producer generates stable identities with shared contract code. Runtime provenance and version evidence pending | FIX-001/002 |
| CR-004 / CR-007 | Datas de publicação, atualização e vigência confundidas | Alta | Separate date fields required by the producer. Runtime provenance pending | FIX-001/002 |
| CR-005 | Parâmetro pode contrariar official-first | Média | Structured conflicts rejected offline. Free-text governance and official-first ordering require runtime acceptance | FIX-002 |
| CR-006 | Descoberta concentrada em fontes oficiais | Média | Skill requires official-first discovery and legitimate complements with demonstrated relevance. Runtime regression pending | Regressão FIX-002 |
| CR-008 | Timestamps individuais imprecisos | Média | UTC execution clock and attempt/retrieval consistency tested offline. Actual timestamp attribution pending | FIX-002 |
| CR-010 | Missing structured tool and attempt evidence | Low | Skill records observed attempt fields and declares incomplete observability. Runtime collection and verification pending | FIX-001/002 |
| CR-011 | Contrato de saída não preserva contexto da atribuição | Alta | Original assignment and run context independently compared at publication. New-session runtime recovery pending | FIX-001/002 |
| CR-012 | Estado do workflow não explícito | Alta | Pendente | FIX-003 |
| CR-013 | Inconsistent source access status and retrieval timestamp | High | Producer enforces retrieval consistency for complete histories. Runtime access evidence pending | FIX-001/002 |
| CR-014 | Missing structured execution attempt history | High | Producer handles complete, partial and unavailable observability. Real telemetry pending | FIX-001/002 |
| CR-015 | Publication accepts a mismatched producer identity | High | Exact A01 / discover-sources / 0.2.0 publication gate verified offline. Generic and historical reads retain their existing contract | FIX-002 |
| CR-016 | CLI errors can expose sensitive arguments or input | High | Safe codes, field paths and descriptions verified offline with synthetic sensitive data | FIX-002 |

## FIX-001 — Research Contract v1.1.0
Implemented after the v0.1.0 GitHub baseline and before extraction. See the [contract, design decisions and compatibility profile](../contracts/research/README.md).

- Contract acceptance verified with synthetic assignments, catalogs and a legacy fixture. Coverage includes access and retrieval consistency (CR-013) and structured attempt history with explicit observability (CR-014). Version 1.1.0 is unreleased.
- Runtime acceptance remains open. FIX-002 must produce v1.1.0 catalogs, verify persistence and recover the original objective and policy in a fresh session. Historical v1.0.0 artifacts remain intact.

## FIX-002 — discover-sources v0.2.0
Final review remediation is implemented. All 47 offline tests pass, including the 42 baseline tests and five publication identity and diagnostic regressions. The synthetic legacy fixture passed read-only validation. The two real catalogs remain pending and are excluded from Git.

Atlas Lab reported isolated dependency provisioning and native revision 2 to 3 in POC-OB-002. Transitive reproducibility remains incomplete. POC-OB-003 reported external canary reads despite Workspace only and one denied external write (LIM-OB-004). A01 installation and integrity, virtual environment validation, separate confidentiality and write isolation checks, and secure concurrent publication remain open. Follow the [deployment and acceptance procedure](DISCOVER-SOURCES-DEPLOYMENT.md) to verify official and complementary discovery, access and telemetry limits, governance conflicts, filesystem boundaries, persistence and recovery in a fresh session. Record effective permissions and verify no unauthorized costs before release.

## FIX-003 — Workflow State Management
Antes da aceitação de WF-001.
- Persistir etapas, estado, dependências, referências a artefatos, checkpoints e falhas.
- Definir transições e retomada sem duplicar efeitos.
- Aceitação: interrupção controlada, nova sessão e reinício completo recuperam a etapa correta; fluxo não entrega catálogos brutos ao A02 antes das etapas previstas; histórico preservado.
