# Technical debt — A01

Status as of 2026-12-01. FIX-001 is implemented and tested offline. Runtime validation remains open.

| ID | Problema | Prioridade | Estado | Entrega |
|---|---|---|---|---|
| CR-001 | Destino de artefatos indefinido na Skill | Alta | Workspace-relative path and no-overwrite policy specified. Runtime persistence pending | FIX-001/002 |
| CR-002 | Ausência de JSON Schema formal | Média | Draft 2020-12 schemas and offline tests implemented | FIX-001 |
| CR-003 / CR-009 | Identidade de fonte instável entre execuções | Média | Stable identity and version semantics specified and tested. Producer adoption pending | FIX-001/002 |
| CR-004 / CR-007 | Datas de publicação, atualização e vigência confundidas | Alta | Date meanings and format validation implemented. Runtime evidence pending | FIX-001/002 |
| CR-005 | Parâmetro pode contrariar official-first | Média | Pendente | FIX-002 |
| CR-006 | Descoberta concentrada em fontes oficiais | Média | Segunda pesquisa demonstrou diversidade segundo relatório | Regressão FIX-002 |
| CR-008 | Timestamps individuais imprecisos | Média | Pendente | FIX-002 |
| CR-010 | Missing structured tool and attempt evidence | Low | Contract defined by CR-014. Runtime collection and verification pending | FIX-001/002 |
| CR-011 | Contrato de saída não preserva contexto da atribuição | Alta | Assignment snapshot and effective defaults implemented. New-session runtime recovery pending | FIX-001/002 |
| CR-012 | Estado do workflow não explícito | Alta | Pendente | FIX-003 |
| CR-013 | Inconsistent source access status and retrieval timestamp | High | Schema rules and mixed-attempt summary policy implemented and tested offline. Producer adoption pending | FIX-001/002 |
| CR-014 | Missing structured execution attempt history | High | Attempt history, observability states and semantic validation implemented and tested offline. Real telemetry pending | FIX-001/002 |

## FIX-001 — Research Contract v1.1.0
Implemented after the v0.1.0 GitHub baseline and before extraction. See the [contract, design decisions and compatibility profile](../contracts/research/README.md).

- Contract acceptance verified with synthetic assignments, catalogs and a legacy fixture. Coverage includes access and retrieval consistency (CR-013) and structured attempt history with explicit observability (CR-014). Version 1.1.0 is unreleased.
- Runtime acceptance remains open. FIX-002 must produce v1.1.0 catalogs, verify persistence and recover the original objective and policy in a fresh session. Historical v1.0.0 artifacts remain intact.

## FIX-002 — discover-sources v0.2.0
Após FIX-001, antes da extração.
- Adotar contrato novo, impor official-first dentro da governança, registrar início/fim e acessos reais, ferramentas e falhas.
- Usar instalação/revisão nativa de Skill e conferir cópias instaladas.
- Aceitação: regressões de descoberta oficial e complementar, limites, acesso bloqueado, segurança, persistência e recuperação passam; nenhuma fonte anterior sobrescrita; ausência de gastos não autorizados.

## FIX-003 — Workflow State Management
Antes da aceitação de WF-001.
- Persistir etapas, estado, dependências, referências a artefatos, checkpoints e falhas.
- Definir transições e retomada sem duplicar efeitos.
- Aceitação: interrupção controlada, nova sessão e reinício completo recuperam a etapa correta; fluxo não entrega catálogos brutos ao A02 antes das etapas previstas; histórico preservado.
