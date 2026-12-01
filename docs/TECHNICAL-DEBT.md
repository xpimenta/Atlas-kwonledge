# Technical debt — A01

Status as of 2026-12-01. FIX-001 and the FIX-002 producer are implemented and tested offline. Scoped FIX-002 acceptance is complete. Atlas Knowledge v0.2.0 includes this work. See [FIX-002 release acceptance](FIX-002-RELEASE-ACCEPTANCE.md).

| ID | Problema | Prioridade | Estado | Entrega |
|---|---|---|---|---|
| CR-001 | Destino de artefatos indefinido na Skill | Alta | Atomic no-replace publisher and read-back tested locally. Runtime publication and read-back reported. Workspace only permits external reads in the tested configuration | FIX-001/002 |
| CR-002 | Ausência de JSON Schema formal | Média | Draft 2020-12 schemas and offline tests implemented | FIX-001 |
| CR-003 / CR-009 | Identidade de fonte instável entre execuções | Média | Producer generates stable identities with shared contract code. Installed producer and catalog validation reported | FIX-001/002 |
| CR-004 / CR-007 | Datas de publicação, atualização e vigência confundidas | Alta | Separate date fields required by the producer. No independent audit of date provenance | FIX-001/002 |
| CR-005 | Parâmetro pode contrariar official-first | Média | Structured conflicts rejected offline. Agent review stopped the contradictory assignment. Independent automated detection of semantic contradictions remains untested | FIX-002 |
| CR-006 | Descoberta concentrada em fontes oficiais | Média | Skill requires official-first discovery and legitimate complements with demonstrated relevance. One official-first run reported five official sources and one independent complement | Regressão FIX-002 |
| CR-008 | Timestamps individuais imprecisos | Média | UTC execution clock and attempt/retrieval consistency tested offline. Precise native timing remains incompletely observable | FIX-002 |
| CR-010 | Missing structured tool and attempt evidence | Low | Skill records observed attempt fields and declares incomplete observability. Functional run reported partial observability | FIX-001/002 |
| CR-011 | Contrato de saída não preserva contexto da atribuição | Alta | Original assignment and run context independently compared at publication. Independent assignment preserved and fresh-session recovery reported | FIX-001/002 |
| CR-012 | Estado do workflow não explícito | Alta | Pendente | FIX-003 |
| CR-013 | Inconsistent source access status and retrieval timestamp | High | Producer enforces retrieval consistency for complete histories. Six successful retrievals and one failed attempt reported with partial observability | FIX-001/002 |
| CR-014 | Missing structured execution attempt history | High | Producer handles complete, partial and unavailable observability. Partial observability reported in functional use; partial and unavailable exercised synthetically | FIX-001/002 |
| CR-015 | Publication accepts a mismatched producer identity | High | Exact A01 / discover-sources / 0.2.0 publication gate verified offline. Generic and historical reads retain their existing contract | FIX-002 |
| CR-016 | CLI errors can expose sensitive arguments or input | High | Safe codes, field paths and descriptions verified offline with synthetic sensitive data | FIX-002 |

## FIX-001 — Research Contract v1.1.0
Implemented after the v0.1.0 GitHub baseline and before extraction. See the [contract, design decisions and compatibility profile](../contracts/research/README.md).

- Contract acceptance verified with synthetic assignments, catalogs and a legacy fixture. Coverage includes access and retrieval consistency (CR-013) and structured attempt history with explicit observability (CR-014). Version 1.1.0 ships with Atlas Knowledge v0.2.0.
- FIX-002 reported v1.1.0 publication, read-back and fresh-session recovery. Both real v1.0.0 catalogs passed reported read-only validation with matching before and after hashes.

## FIX-002 — discover-sources v0.2.0
Implementation and scoped acceptance are complete. All 47 offline tests pass. See [FIX-002 release acceptance](FIX-002-RELEASE-ACCEPTANCE.md) for the release limitations and the [platform register](PLATFORM-CAPABILITIES.md) for LIM-OB-002 through LIM-OB-005.

## FIX-003 — Workflow State Management
Antes da aceitação de WF-001.
- Persistir etapas, estado, dependências, referências a artefatos, checkpoints e falhas.
- Definir transições e retomada sem duplicar efeitos.
- Aceitação: interrupção controlada, nova sessão e reinício completo recuperam a etapa correta; fluxo não entrega catálogos brutos ao A02 antes das etapas previstas; histórico preservado.
