# Technical debt — A01

Estado: 2026-12-01. Nenhuma correção abaixo foi implementada por este pacote.

| ID | Problema | Prioridade | Estado | Entrega |
|---|---|---|---|---|
| CR-001 | Destino de artefatos indefinido na Skill | Alta | Workaround por atribuição | FIX-001/002 |
| CR-002 | Ausência de JSON Schema formal | Média | Pendente | FIX-001 |
| CR-003 / CR-009 | Identidade de fonte instável entre execuções | Média | Pendente | FIX-001 |
| CR-004 / CR-007 | Datas de publicação, atualização e vigência confundidas | Alta | Melhoria reportada, não verificada integralmente | FIX-001/002 |
| CR-005 | Parâmetro pode contrariar official-first | Média | Pendente | FIX-002 |
| CR-006 | Descoberta concentrada em fontes oficiais | Média | Segunda pesquisa demonstrou diversidade segundo relatório | Regressão FIX-002 |
| CR-008 | Timestamps individuais imprecisos | Média | Pendente | FIX-002 |
| CR-010 | Falta de evidência estruturada de ferramentas e tentativas | Baixa | Pendente | FIX-002 |
| CR-011 | Contrato de saída não preserva contexto da atribuição | Alta | Pendente | FIX-001 |
| CR-012 | Estado do workflow não explícito | Alta | Pendente | FIX-003 |

## FIX-001 — Research Contract v1.1.0
Após baseline v0.1.0, antes da extração.
- Preservar objetivo, política, idiomas, tipos e restrições da atribuição original; metadados de execução e versão.
- Definir identidade estável de fonte e distinguir identidade de versão/retrieval.
- Separar published_at, last_updated_at, content_effective_at e retrieved_at; usar null sem evidência.
- Definir destino autorizado e JSON Schema formal.
- Aceitação: schema valida exemplo válido, rejeita campo obrigatório ausente; recuperação em nova sessão comprova objetivo e política; catálogos v1.0.0 permanecem intactos e compatibilidade é documentada sem inventar metadados.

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
