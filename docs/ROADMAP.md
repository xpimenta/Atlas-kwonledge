# Roadmap — ALAS v1.0

Baseline vigente aprovada na Action 060. F01 está concluída. A sequência abaixo define a prioridade; as fases mantêm os seus IDs e detalham o trabalho. [ADR-012](adr/ADR-012.md)

## Action 060 — Sequência do MVP

| Ordem | Marco e estado | Dependência e evidência de saída |
|---|---|---|
| 1 | **Passagem A01→A02 reportada em Atlas Lab.** Publicação unitária e um recorte de currículo AI-901 implementados e testados offline (F02/F03). | Verificar a publicação e o mapa com o candidato aprovado da Action 068 e um recorte autorizado. Exercitar entrega duplicada, nova sessão OpenBot, integração entre agentes e o lock no alvo. Evidência parcial para AC-002–004 e E2E-001. |
| 2 | **Pendente.** Diagnóstico sintético e primeiro plano (F04/F05). | Após publicação da secção de currículo, antecipar o diagnóstico de A06. A03 interpreta os resultados e A04 produz o plano. Vincular os artefactos à atribuição sintética e ao objetivo do ensaio. Evidência parcial para AC-005/007/011/012 e E2E-002. |
| 3 | **Pendente.** Sessão, avaliação independente, adaptação e coordenação mínima (F05/F06). | A05 ensina a partir do plano e currículo; A06 avalia com itens inéditos. A03 atualiza o perfil e A04 adapta a estratégia com base nos resultados. A00 coordena o percurso e regista dependências, resultados e falhas. Antecipar a coordenação mínima junto da primeira passagem. Registar intervenções humanas iniciais. Evidência parcial para AC-006/008–013 e E2E-003/004. |
| 4 | **Pendente.** Robustez operacional progressiva (F02/F06). | Completar FIX-003 antes de aceitar WF-001. Verificar interrupção, recuperação em nova sessão e reinício completo, repetição segura, falhas e limites de autorização. Validar rotinas nativas, revisões espaçadas e proatividade no alvo. Cobrir AC-014 e E2E-005–008. |
| 5 | **Pendente.** Aceitação integral do MVP e experimentação real (F07). | Cumprir os Must, o DoD e os cenários E2E aplicáveis. Completar currículo AI-901, retenção, simulados, três métodos e três ciclos de adaptação conforme a baseline. Adaptar e executar a avaliação empírica de extração com adjudicação independente e os limiares aprovados. Medir sucesso tecnológico e pedagógico separadamente. Dados privados só entram após os controlos e testes do [ADR-011](adr/ADR-011.md). |
| 6 | **Concluído na Action 063.** Atualização da skill global openbot-engineering para v0.6.0. | POC-OB-012 consolidou a evidência experimental reportada. CAP-OB-012–014 e LIM-OB-006–007 registam as capacidades e limitações observadas. [Registo experimental](PLATFORM-CAPABILITIES.md#actions-062063--execução-nativa-e-revisão-a-jusante) |

O ensaio sintético demonstra a integração e a adaptação do plano. A aprendizagem real, a retenção, a proatividade e a aceitação integral exigem os ensaios e os controlos posteriores. AC-002 permanece aberto. [Aceitação](ACCEPTANCE.md) · [Requisitos MoSCoW](REQUIREMENTS.md)

### Estado das capacidades na Action 060

| Estado | Capacidade ou evidência |
|---|---|
| Implementado e testado offline | FIX-001, Research Contract v1.1.0, e extração v0.1.0 com contratos, validação, persistência, recuperação e avaliação estrutural do piloto. Preservam-se o código, os resultados, os datasets e os achados em aberto. |
| Aceitação circunscrita | FIX-002, descoberta v0.2.0 e AC-001, com validação e recuperação em nova sessão reportadas. [Registo da release](FIX-002-RELEASE-ACCEPTANCE.md) |
| Verificação experimental reportada | Actions 056–058: instalação nativa, persistência, recuperação e invocações temporárias com respostas estruturadas, no escopo observado. Comunicação interagentes tem evidência parcial de laboratório. Transferência autorizada de artefactos e recuperação do fluxo integrado ficam por verificar no alvo. |
| Adiado | Motor semântico Python, callbacks para rotas V3/V4 dentro de A01, diário por invocação, reservas de chamadas, passes separados de cobertura e corroboração e recibos do piloto por operação. A avaliação empírica e os controlos determinísticos continuam necessários. [Aceitação da extração](EXTRACT-KNOWLEDGE-ACCEPTANCE.md) |

## Action 064 — Extração nativa de A01

A implementação local de extract-knowledge v0.2.0 usa um turno semântico nativo e o Raw Extraction Contract 0.2.0. O utilitário vincula citações exatas a posições e digests na captura autorizada. A entrega contém candidatos explicitamente não validados e proveniência para A02. A Action 062 reportou que a revisão detetou um candidato deliberadamente defeituoso e corrigiu referências incorretas. A Action 063 consolidou os resultados na skill global v0.6.0. [Contrato do bruto](../contracts/extraction/RAW.md) · [Registo experimental](PLATFORM-CAPABILITIES.md#actions-062063--execução-nativa-e-revisão-a-jusante)

A Action 064 definiu como próximo passo a revisão de um único candidato por A02, com disposições separadas de fidelidade e correção técnica vinculadas à revisão e à evidência exatas. Ensaiar a passagem A01→A02 em Atlas Lab com uma competência AI-901, uma fonte oficial pública autorizada e o caso sintético defeituoso, dentro dos controlos do ensaio. A integração nativa, a publicação, o currículo e a avaliação empírica ficam pendentes. AC-002, AC-003 e AC-004 permanecem abertos. [Plano de aceitação](EXTRACT-KNOWLEDGE-ACCEPTANCE.md#action-060--aceitação-do-perfil-nativo)

## Action 066 — Revisão de conhecimento por A02

`validate-knowledge` v0.1.0 prepara uma revisão de um único candidato autorizado. Reutiliza a verificação de A01 para abrir o artefacto e a evidência exatos. O turno nativo produz avaliações separadas de fidelidade e correção técnica. O contrato vincula cada disposição à versão do artefacto, ao candidato, à revisão e à evidência. A aprovação exige suporte nos dois juízos, nas verificações técnicas e nas referências, além da resolução dos controlos de risco aplicáveis. A revisão imutável pode ser recuperada localmente sem repetir o turno. [Contrato de revisão](../contracts/review/README.md)

O próximo passo é executar uma passagem autorizada A01→A02 em Atlas Lab para uma competência AI-901, com uma captura oficial autorizada e o caso sintético com um qualificador omitido. Confirmar a decisão, o acesso em nova sessão e a repetição da entrega com o mesmo resultado durável. A implementação de publicação da base e do currículo, a verificação adicional para decisões de risco e a avaliação empírica ficam pendentes. AC-002, AC-003 e AC-004 permanecem abertos. [Plano de aceitação](EXTRACT-KNOWLEDGE-ACCEPTANCE.md#action-060--aceitação-do-perfil-nativo)

## Action 067.A — Revisão do candidato completo

A Action 067 suspendeu a publicação após reproduzir uma aprovação offline que ignorava uma limitação contraditória e uma incerteza. O contrato de A02 agora exige avaliações de fidelidade e correção técnica para todos os campos estruturados fornecidos, com evidência vinculada, e bloqueia a aprovação se algum parecer obrigatório faltar ou deixar uma questão material por resolver. As regressões offline exercitam o caso contraditório e a aprovação de um candidato coerente. A passagem nativa no Atlas Lab e a avaliação semântica continuam pendentes. AC-002, AC-003 e AC-004 permanecem abertos. [Contrato de revisão](../contracts/review/README.md)

## Actions 068 e 069 · Publicação e currículo de A02

A Action 068 reportou descoberta, extração de quatro candidatos brutos e revisão complementar em Atlas Lab. A02 aprovou um candidato real e devolveu `correction_required` para um candidato sintético defeituoso separado. Um novo processo CLI recuperou a revisão sem outro turno semântico. Entrega nativa duplicada, recuperação em nova sessão OpenBot, integração persistente entre agentes e verificação completa do lock continuam por testar. [Aceitação do perfil nativo](EXTRACT-KNOWLEDGE-ACCEPTANCE.md#action-068--execução-reportada-no-atlas-lab)

A Action 069 implementou publicação imutável de uma unidade aprovada e `build-curriculum` para um recorte AI-901. Os testes offline usaram um candidato sintético. O próximo passo é reutilizar a revisão real reportada, com inputs autorizados, e verificar a unidade e o mapa parcial em Atlas Lab. AC-002, AC-003 e AC-004 permanecem abertos. [Contratos e exemplo](../contracts/curriculum/README.md)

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
- [x] F03.01 Implementar a extração nativa de A01 e os testes offline do bruto rastreável. Preservada a implementação de descoberta (AC-001).
- [ ] F03.01 Verificar em Atlas Lab a execução nativa da extração para AC-002.
- [x] F03.02 Versionar o contrato do bruto, a referência de entrega e a recuperação local.
- [x] F03.02 Versionar a decisão mínima de A02, vinculada à revisão e à evidência exatas.
- [ ] F03.03 Executar pesquisa real AI-901 e revisar fontes vigentes.
- [x] F03.04 Implementar a revisão de fidelidade e validação técnica de um candidato por A02 e testar offline.
- [ ] F03.04 Verificar A02 em Atlas Lab, incluindo publicação de conhecimento validado e currículo. A revisão foi reportada na Action 068 e os contratos de saída passaram testes offline na Action 069 (AC-003/004).
- [ ] F03.05 Integrar A01→A02 nativamente e validar base publicada e currículo para uma competência. Adaptar EX-01–EX-15 e o procedimento empírico do piloto v0.2.0 para a aceitação posterior de E2E-001 e AC-002–004.

## F04 — Learning Intelligence
- [ ] F04.01 Criar e validar A03 Learning Analyst (AC-005/006).
- [ ] F04.02 Antecipar uma interface mínima de A06 para executar diagnóstico independente sintético antes de A03 produzir o perfil inicial.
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
A01 → A02, com coordenação mínima de A00. Antecipar A06 para o diagnóstico, seguir com A03, A04 e A05 e voltar a A06 para a avaliação posterior. A03 e A04 fecham o ciclo com perfil atualizado e plano adaptado. A coordenação humana inicial é admissível com registo de intervenção. As fases completam a configuração e a aceitação dos sete papéis.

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
- [x] Implementar o perfil nativo de extração e testar offline. Preservado o perfil v0.1.0.
- [ ] Validar a extração nativa no alvo e integrar a catalogação.
- [ ] Validar A01 segundo DoD e AC-001/002.
- [x] Implementar o perfil unitário de A02 e testar os controlos offline.
- [ ] Verificar a validação técnica de A02 no alvo.
- [ ] FIX-003 — Workflow State Management: checkpoints, retomada, teste após reinício do OpenBot.
- [ ] Criar WF-001 Knowledge Pipeline e executar E2E-001.

Ver [TECHNICAL-DEBT.md](TECHNICAL-DEBT.md) para critérios de correção. A organização e o deployment nativo de workflows ainda precisam de verificação prática.

## Action 046.1 — Arquitetura e planejamento

**Registo histórico de F03.01–F03.02** · extract-knowledge v0.1.0 foi implementado e testado offline. O perfil e as pendências de aceitação desse percurso ficam preservados. A Action 060 define o percurso ativo para AC-002. [Especificação](EXTRACT-KNOWLEDGE-SPECIFICATION.md) · [Registo da Action 047](EXTRACT-KNOWLEDGE-ACCEPTANCE.md)

**Incrementos futuros** · Avaliar ingestão documental como skills de A01, governança de fontes por objetivo e extensões versionadas do Research Contract mediante aprovação. Integrar tratamento de conflitos curriculares com A02 e transferência automatizada de evidências quando acesso, integridade e recuperação estiverem demonstrados. Em F06, projetar clarify-learning-goal e o Learning Goal Contract com A00 e planejar a aceitação ponta a ponta de solicitações naturais. Agendar os cenários acadêmico e de referência após as respectivas dependências. [Design proposto](LEARNING-GOAL-DESIGN.md) · [Planejamento de aceitação](ACCEPTANCE.md#planejamento-de-aceitação-futura)

## Action 051.A · Roadmap multiaprendiz

O suporte multiaprendiz é um requisito aprovado. Os casos iniciais são preparação para Microsoft AI-901 e estudos universitários de enfermagem, com aprendizes distintos. Os marcos abaixo são futuros. Os ensaios iniciais do ciclo funcional usam dados sintéticos e fontes públicas autorizadas. Antes de implementar capacidades dependentes do aprendiz, definir os contratos de identidade e titularidade. O gate de autorização e isolamento efetivo precede a admissão de dados privados. [ADR-011](adr/ADR-011.md)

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

## Action 073 — Fundação e próximo incremento

Actions 071, 072 e 072.A acrescentaram recuperação reportada em nova sessão OpenBot, publicação de uma unidade e currículo parcial e comunicação entre identidades staging persistentes. A UI foi confirmada visualmente pelo operador; execução e integridade foram reportadas pelos agentes. [Evidência e limites](PLATFORM-CAPABILITIES.md#actions-071-072-e-072a--consolidação-na-action-073). Reinício completo, repetição nativa e confidencialidade continuam pendentes; AC-002–004 abertos.

- [x] Fundação mínima de identidade/titularidade v0.1.0, verificação determinística e fixtures de dois aprendizes/três objetivos; regressões offline. Cumpre a parcela lógica inicial do marco 1 da Action 051.A, sem concluir ciclo de vida administrativo ou isolamento.
- [ ] **Próxima implementação: diagnóstico sintético inicial A06**, uma competência AI-901, objetivo `ai901-a`, com autorização antes de contexto/processamento/persistência e avaliação vinculada ao aprendiz/objetivo. Usar conhecimento público validado autorizado e explicitar lacunas do currículo parcial; preservar separação de gabaritos. Não implementar nesta ação.
- [ ] A03 → A04 → A05 após o diagnóstico, usando a [interface mínima](../contracts/identity/README.md#future-skills).

Sem integração WhatsApp, dados reais ou admissão de dados privados antes do gate ADR-011.

## Action 075 — Incremento A06 em código-fonte

- [x] Diagnóstico sintético inicial para `synthetic-a` / `ai901-a`: contratos,
  gabarito congelado, três dimensões, CLI de passagem nativa e testes offline.
- [ ] Menor passo seguinte: um ensaio nativo A06 autorizado em Atlas Lab, sem gasto
  adicional, sobre uma unidade/currículo previamente validados no runtime. Congelar
  rubrica antes das respostas e comparar a correção com expectativas predefinidas;
  verificar retomada e os dois artefactos do handoff A03 sem implementar A03.

A síntese de fala mantém-se fora das perguntas enquanto não houver cobertura
validada. Retenção, isolamento, dados reais e AC-002/003/004/011/012 permanecem
pendentes. O registo da Action 073 acima é histórico.
[Relatório](A06-INDEPENDENT-DIAGNOSTIC.md)

## Actions 079–080.B — conhecimento e avaliação com múltiplas unidades

A Action 079 parou por cobertura insuficiente. A Action 079.A não validou os três
candidatos restantes da Action 068 nem demonstrou a sua adequação conjunta.

A Action 080.A concluiu a implementação do currículo multiunidade 0.2.0 no A02.
A Action 080.B concluiu a integração no A06 através do contrato de avaliação
0.3.0. A suite offline passou com **191 testes**. O próximo passo é o ensaio
multiunidade no Atlas Lab, mediante autorização própria, para verificar a
execução nativa e a suficiência semântica do conhecimento aprovado. Se a
cobertura for insuficiente, o A06 deve parar antes das perguntas e sem nota.

A aceitação formal continua pendente. Todos os critérios que estavam abertos
permanecem abertos. [Relatório de implementação e guia do ensaio](A080-MULTI-UNIT-KNOWLEDGE.md).

## Action 086 — A03 source increment (incomplete)

[Implementation status and reported Actions 082–085 evidence](A086-INITIAL-LEARNER-PROFILE.md).
Native execution is pending; all acceptance criteria remain open.

Action 086.A completes the offline schema and regression increment: 204 tests
(191 existing + 13 A03). Native verification remains pending; all criteria open.

Action 116: separação mínima de custódia A06 e publicação A03, recibo 0.1.0 e perfil
0.4.0 opt-in em código-fonte. Próximo ensaio autorizado: confirmar versão/ferramentas
nativas, autenticidade contextual da entrega, projeção autorizada entre roots e
recuperação sem novo turno semântico. Nenhum AC é encerrado. [Guia](A116-CROSS-AGENT-ARTIFACT-CUSTODY.md).
