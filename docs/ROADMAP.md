# Roadmap — ALAS v1.0

Updated on 2026-12-01. Foundation is complete. FIX-001 adds the offline contract. FIX-002 implementation and scoped acceptance for discover-sources v0.2.0 are complete. OpenBot capabilities remain subject to runtime verification.

## F01 — Foundation [CONCLUÍDA]
- [x] CL-001 Objetivos e escopo
- [x] CL-002 Autonomia proativa
- [x] CL-003 Interação e governança
- [x] CL-004 Conhecimento e memória
- [x] CL-005 Estratégia e avaliação
- [x] CL-006 Responsabilidades dos agentes
- [x] CL-007 Escopo, critérios e DoD
- [x] Consolidar baseline documental v1.0

## F02 — OpenBot Setup [EM ANDAMENTO]
- [x] F02.01 Identificar produto/distribuição exata, versão, instalação, ambiente e acesso atual.
- [ ] F02.02 Verificar documentação e capacidades reais: agentes, ferramentas web, arquivos, memória, comunicação, agendamento, eventos e canais de notificações; mapear limitações e alternativas simples.
- [ ] F02.03 Configurar ambiente e modelos/provedores; aprovar orçamento adicional mensal e definir limites de execução/custo, sem ativar novas despesas não autorizadas.
- [ ] F02.04 Executar smoke tests mínimos de ferramentas, persistência e comunicação; preparar workspace, registrar resultados e lacunas. Testes mais completos durante integração.

Saída esperada: ambiente utilizável para A01, capacidades verificadas ou limitações explícitas, orçamento autorizado ou operação sem despesa adicional. Se alguma capacidade obrigatória estiver ausente, documentar alternativa ou impedimento; não alterar escopo unilateralmente.

### F02 — OpenBot experimental track

The [platform capability register](PLATFORM-CAPABILITIES.md) defines evidence status, limitations and expected results.

- POC-OB-001 — Native skills and scripts. Experimentally reported by Atlas Lab. Independent review of the experimental evidence remains open.
- [ ] POC-OB-002 — Isolated dependencies and native skill revision.
- [ ] POC-OB-003 — Filesystem isolation and permissions.
- [ ] POC-OB-004 — Persistence and session recovery.
- [ ] POC-OB-005 — Inter-agent communication.
- [ ] POC-OB-006 — Shared workspace and artifact transfer.
- [ ] POC-OB-007 — Workflows and delegation.
- [ ] POC-OB-008 — Routines and proactivity.
- [ ] POC-OB-009 — Tables.
- [ ] POC-OB-010 — Observability and context engineering.

## F03 — Knowledge Pipeline [EM ANDAMENTO]
- [ ] F03.01 Clarificar, especificar, implementar e testar A01 Knowledge Explorer (AC-001/002).
- [ ] F03.02 Definir artefatos e contratos técnicos mínimos para coleta e passagem de dados.
- [ ] F03.03 Executar pesquisa real AI-901 e revisar fontes vigentes.
- [ ] F03.04 Clarificar, especificar, implementar e testar A02 Subject Matter Expert (AC-003/004).
- [ ] F03.05 Integrar A01→A02 e validar base publicada e currículo; preparar E2E-001.

## F04 — Learning Intelligence
- [ ] F04.01 Criar e validar A03 Learning Analyst (AC-005/006).
- [ ] F04.02 Preparar diagnóstico inicial e perfil, usando diagnóstico independente quando A06 estiver disponível.
- [ ] F04.03 Criar e validar A04 Learning Strategist (AC-007/008).
- [ ] F04.04 Definir métodos, hipóteses e primeiros experimentos.
- [ ] F04.05 Gerar primeiro plano personalizado; completar diagnóstico e validar E2E-002 após integração com A06.

## F05 — Learning & Assessment
- [ ] F05.01 Criar e validar A05 Personalized Tutor (AC-009/010).
- [ ] F05.02 Criar e validar A06 Independent Assessor (AC-011/012).
- [ ] F05.03 Executar diagnóstico independente real antes da sessão correspondente; atualizar perfil e plano.
- [ ] F05.04 Executar sessão e avaliação independente; testar retenção conforme intervalos.
- [ ] F05.05 Validar feedback e adaptação do plano (E2E-002/003/004, inicialmente com coordenação manual quando necessário).

## F06 — Orchestration & Memory
- [ ] F06.01 Criar e validar A00 Orchestrator (AC-013/014).
- [ ] F06.02 Integrar memória compartilhada e controles de propriedade/acesso.
- [ ] F06.03 Implementar comunicação, delegação limitada, eventos e proteções.
- [ ] F06.04 Validar retomada, falhas e recuperação de estado.
- [ ] F06.05 Automatizar revisões/notificações, validar cenários E2E aplicáveis e DoD do MVP.

## F07 — Real-world Experiment
- [ ] F07.01 Executar ciclos reais de preparação AI-901.
- [ ] F07.02 Medir retenção, domínio, aplicação e consistência em simulados.
- [ ] F07.03 Comparar pelo menos três métodos e demonstrar pelo menos três ciclos de adaptação.
- [ ] F07.04 Avaliar tecnologia, custo, autonomia e eficiência separadamente dos resultados pedagógicos.
- [ ] F07.05 Documentar limitações, resultados, preparação para exame e propostas de evolução.

## Ordem de criação
A01 → A02 → A03 → A04 → A05 → A06 → A00. Inicialmente coordenação humana; não tratar diagnóstico provisório como avaliação independente. O roadmap preserva essa ordem e completa dependências de A06 em F05; se necessário, testar antecipadamente uma interface mínima do avaliador sem alterar os papéis aprovados.

## Ciclo reutilizável de implementação
Clarification → Specification → Implementation → Testing → Validation → Integration. Para cada agente: Identity, Mission, Responsibilities, Boundaries, Inputs, Outputs, Tools, Memory, Instructions, Guardrails, Acceptance Criteria e Test Scenarios. Usar DoD em ACCEPTANCE.md.

## Estado de transição
F01 encerrada. OpenBot 0.81.3 e Codex CLI 0.172.0 identificados; provider ChatGPT utilizado. Na baseline v0.1.0, o A01 tinha instruções persistidas e discover-sources instalado na revisão nativa 2. A promoção para v0.2.0 (revisão 3) foi reportada no FIX-002. Duas pesquisas produziram 25 fontes reportadas; recuperação entre sessões demonstrada pelo relatório do agente. A01 ainda não satisfaz o DoD integral. Para a promoção do A01, o relato confirmou Workspace only e Computer Use desativado. O operador confirmou local scripts desativados, sem confirmação por metadados de runtime. A leitura externa do canário sintético foi possível e a tentativa de escrita externa foi negada. Workspace only permanece insuficiente como barreira de confidencialidade. Reinício completo, comunicação, eventos e orçamento mensal continuam pendentes. Nenhuma despesa adicional foi autorizada.

## F02/F03 — Incremento operacional e versionamento

- [x] Identificar ambiente e provider; criar A01 e persistir AGENTS.md.
- [x] Criar e revisar discover-sources v0.1.0.
- [x] Testar descoberta oficial (aceita com ressalvas) e complementar (evidência reportada).
- [x] Testar recuperação em nova sessão (evidência reportada).
- [x] Registrar dívida técnica.
- [x] Clonar repositório, preparar diretórios e .gitignore; localizar e comparar cópias da Skill (resultado fornecido pelo utilizador).
- [x] Record the A01 instructions, Skill, manifest, and sanitized evidence in the versioned baseline.
- [ ] Organizar pasta Atlas Knowledge no OpenBot.
- [x] Registar as permissões observadas na promoção do A01 e os limites das verificações, com evidência fornecida pelo operador e reportada pelos agentes.
- [ ] Definir e verificar os controlos de despesas adicionais.
- [ ] Revisar ADRs e política de Context Engineering.
- [x] Establish the GitHub implementation baseline. The repository records commit `55cb1f8` on `origin/main` with local tag `v0.1.0`, and the FIX-001 branch tracks `origin/fix/research-contract-v1.1`.
- [x] FIX-001 — [Research Contract v1.1.0](../contracts/research/README.md) implemented and tested offline with synthetic fixtures, including CR-013 access and retrieval consistency and CR-014 structured execution attempts. Version 1.1.0 is included in Atlas Knowledge v0.2.0. Scoped runtime use of the contract was reported under FIX-002.
- [x] FIX-002 — Implement discover-sources v0.2.0 and remediate CR-015 publication identity and CR-016 safe CLI diagnostics (47 passing, including all 42 baseline tests).
- [x] FIX-002 scoped acceptance — [FIX-002 release acceptance](FIX-002-RELEASE-ACCEPTANCE.md). Native staging and promotion, functional research, fresh-session recovery and both historical checks were reported. Included in Atlas Knowledge v0.2.0.
- [ ] Criar e testar extract-knowledge e catalog-knowledge.
- [ ] Validar A01 segundo DoD e AC-001/002.
- [ ] Criar A02 e testar validação técnica.
- [ ] FIX-003 — Workflow State Management: checkpoints, retomada, teste após reinício do OpenBot.
- [ ] Criar WF-001 Knowledge Pipeline e executar E2E-001.

Ver [TECHNICAL-DEBT.md](TECHNICAL-DEBT.md) para critérios de correção. A organização e o deployment nativo de workflows ainda precisam de verificação prática.

## Action 046.1 — Arquitetura e planejamento

**Incremento atual em F03.01–F03.02** · extract-knowledge v0.1.0 foi implementado e testado offline. A instalação de staging, as provas de runtime e a avaliação semântica de AC-002 estão pendentes. [Especificação](EXTRACT-KNOWLEDGE-SPECIFICATION.md) · [Registo da Action 047](EXTRACT-KNOWLEDGE-ACCEPTANCE.md)

**Incrementos futuros** · Avaliar ingestão documental como skills de A01, governança de fontes por objetivo e extensões versionadas do Research Contract mediante aprovação. Integrar tratamento de conflitos curriculares com A02 e transferência automatizada de evidências quando acesso, integridade e recuperação estiverem demonstrados. Em F06, projetar clarify-learning-goal e o Learning Goal Contract com A00 e planejar a aceitação ponta a ponta de solicitações naturais. Agendar os cenários acadêmico e de referência após as respectivas dependências. A ordem de criação e as responsabilidades dos sete agentes continuam vigentes. [Design proposto](LEARNING-GOAL-DESIGN.md) · [Planejamento de aceitação](ACCEPTANCE.md#planejamento-de-aceitação-futura)

## Action 051.A · Roadmap multiaprendiz

O suporte multiaprendiz é um requisito aprovado. Os casos iniciais são preparação para Microsoft AI-901 e estudos universitários de enfermagem, com aprendizes distintos. Os marcos abaixo são futuros. O incremento extract-knowledge prossegue no escopo vigente e AC-002 segue aberto. [ADR-011](adr/ADR-011.md)

| Ordem | Marco futuro | Dependência e resultado esperado |
|---|---|---|
| 1 | Identidade, ciclo de vida e propriedade dos dados | Especificar primeiro os contratos de identidade e propriedade. Definir registo, verificação de autorização, suspensão, revogação e titularidade dos dados por aprendiz e, quando aplicável, por objetivo. Esses contratos precedem a implementação de capacidades dependentes do aprendiz. |
| 2 | Registo, autorização e vinculação de canal | Implementar resolução determinística e registo autorizado após os contratos. Validar o identificador do remetente de WhatsApp exposto pela integração e vinculá-lo ao aprendiz autorizado, com regras para alterações e revogação. |
| 3 | Isolamento de objetivos e visibilidade do conhecimento | Associar as operações e os dados ao aprendiz e objetivo autorizados. Separar material privado de conhecimento público validado e definir autorização, proveniência e escopo para reutilização deste último. |
| 4 | Sessões, memória, runtime e prevenção de fugas | Avaliar topologia e armazenamento, exercitar a separação de contexto e validar a fronteira efetiva nas leituras e escritas com canários sintéticos autorizados. Validar a confidencialidade antes de admitir dados privados, conforme LIM-OB-004. |
| 5 | Orquestração, rotinas e notificações | Propagar e revalidar aprendiz, objetivo e destino autorizado em delegações, tarefas retomadas, eventos, rotinas e notificações. Usar os papéis existentes. |
| 6 | Execução concorrente | Testar sessões simultâneas e retomadas com filas, memória, artefactos e entregas independentes. Cobrir tentativas de acesso cruzado durante a execução concorrente. |
| 7 | Exportação e eliminação independentes | Exercitar exportação e eliminação autorizadas por aprendiz. Verificar os objetivos afetados, derivados, tarefas pendentes e retenções aplicáveis. Preservar dados dos outros aprendizes e conhecimento público partilhável. |

O isolamento efetivo é uma condição de entrada de dados privados em qualquer marco. As escolhas de topologia e armazenamento dependem das evidências no ambiente alvo. [LIM-OB-004](PLATFORM-CAPABILITIES.md#poc-ob-003--workspace-only-filesystem-access) · [Cenários de aceitação](ACCEPTANCE.md#aceitação-futura-multiaprendiz)
