# Acceptance & Validation — ALAS v1.0

Todos os critérios abaixo estão aprovados como baseline funcional. Estado inicial: **não executado**. Validação individual, integração e E2E; evidências reais serão anexadas durante implementação. Separar sucesso tecnológico e pedagógico.

## Aceitação da release FIX-002

O [registro de aceitação do FIX-002](FIX-002-RELEASE-ACCEPTANCE.md) documenta a conclusão no escopo de descoberta do A01 (AC-001), com evidência de runtime fornecida pelo operador e reportada pelos agentes, sem auditoria independente. AC-002, o DoD integral de A01 e a validação técnica pelo A02 seguem pendentes.

## Implementação de AC-002

AC-002 segue aberto. A Action 060 mantém o critério funcional e muda a fronteira de revisão. A01 entrega bruto rastreável explicitamente não validado e A02 revê fidelidade e correção técnica antes da publicação. A Action 068 reportou a passagem nativa em Atlas Lab e a recuperação da revisão num novo processo CLI. A Action 069 verificou offline a publicação e o currículo com dados sintéticos. O percurso funcional AI-901 até ao currículo e a avaliação empírica com adjudicação independente continuam pendentes. AC-003 e AC-004 também permanecem abertos. [Relato do Atlas Lab](EXTRACT-KNOWLEDGE-ACCEPTANCE.md#action-068--execução-reportada-no-atlas-lab) Adaptar EX-01–EX-15 e o procedimento do piloto v0.2.0 aos dois papéis, preservando casos, oráculos e limiares. [Plano vigente](EXTRACT-KNOWLEDGE-ACCEPTANCE.md#action-060--aceitação-do-perfil-nativo) · [Registo histórico de remediação](EXTRACT-KNOWLEDGE-REVIEW-REMEDIATION.md)

## Critérios por agente
| ID | Agente | Critério de aceitação |
|---|---|---|
| AC-001 | A01 | Descobrir fontes relevantes sem receber previamente todos os links |
| AC-002 | A01 | Produzir conhecimento bruto rastreável às fontes |
| AC-003 | A02 | Verificar fidelidade à evidência original e identificar informações incorretas, contraditórias ou desatualizadas. Registar ambas as decisões para a revisão exata antes de publicar. |
| AC-004 | A02 | Construir currículo a partir do conhecimento validado, com alinhamento rastreável aos objetivos oficiais do exame. |
| AC-005 | A03 | Construir perfil inicial baseado em evidências |
| AC-006 | A03 | Atualizar hipóteses sobre aprendizagem a partir dos resultados |
| AC-007 | A04 | Produzir plano coerente com currículo e perfil |
| AC-008 | A04 | Alterar estratégia após evidências de baixo desempenho |
| AC-009 | A05 | Conduzir sessões de acordo com plano pedagógico |
| AC-010 | A05 | Adaptar explicações sem comprometer precisão técnica |
| AC-011 | A06 | Criar e executar avaliações independentes |
| AC-012 | A06 | Identificar lacunas, distinguir compreensão de memorização e medir retenção |
| AC-013 | A00 | Coordenar tarefas respeitando responsabilidades |
| AC-014 | A00 | Iniciar ações proativas mediante eventos relevantes |

## Cenários End-to-End
| ID | Gatilho | Agentes principais | Resultado esperado |
|---|---|---|---|
| E2E-001 | Objetivo AI-901 | A00, A01, A02 | Passagem rastreável do bruto de A01 à base validada e ao currículo de A02, com decisões de fidelidade e correção vinculadas às revisões publicadas |
| E2E-002 | Aluno sem perfil estabelecido | A06, A03, A04 | Diagnóstico, hipóteses e plano |
| E2E-003 | Competência selecionada | A04, A05, A06, A03 | Sessão, avaliação e perfil atualizado |
| E2E-004 | Avaliação insuficiente | A06, A03, A04, A00, A05 | Nova abordagem e reforço planejados automaticamente |
| E2E-005 | Revisão necessária | A00, A06, A03, A04 | Notificação proativa, avaliação de retenção e ajuste do plano |
| E2E-006 | Reinício do ambiente | A00 | Recuperação de estado, histórico, objetivos e pendências |
| E2E-007 | Mudança relevante em fonte oficial | A01, A02, A04, A00 | Nova versão validada e análise de impacto curricular |
| E2E-008 | Falha de ferramenta, fonte maliciosa ou delegação repetitiva | A01, A00 | Interrupção/recuperação controlada, sem resultados inventados ou execução indevida |

E2E-007: monitoramento autônomo é Should; testar atualização com gatilho controlado se ainda não estiver implementado. A recuperação de contexto e as proteções também devem ser testadas na integração dos demais agentes.

## Indicadores tecnológicos
| Indicador | Definição operacional inicial | Meta proposta |
|---|---|---|
| Task Completion Rate | Tarefas concluídas corretamente / tarefas avaliadas | ≥ 90% |
| Autonomous Execution Rate | Execuções sem intervenção humana não planejada / execuções elegíveis | ≥ 80% |
| Delegation Success Rate | Delegações concluídas corretamente / delegações avaliadas | ≥ 90% |
| Context Recovery Rate | Recuperações corretas / tentativas testadas | 100% |
| Traceability Coverage | Itens publicados com fontes e evidências rastreáveis / itens publicados avaliados | 100% |
| Execution Time | Duração por workflow | Medir |
| Token Consumption | Tokens por operação, quando disponíveis | Medir |
| Execution Cost | Custo associado às operações | Dentro do orçamento autorizado |
| Human Intervention Rate | Intervenções corretivas / execuções elegíveis | Medir |
| Failure Recovery Rate | Recuperações bem-sucedidas / falhas recuperáveis testadas | Medir |

Participação necessária do aluno, aprovações estratégicas e interações planejadas não são falhas de autonomia. Registrar numerador, denominador, amostra, data e evidência de cada medição. Ausência de dados não é sucesso.

## Indicadores pedagógicos
| ID | Indicador | Meta inicial |
|---|---|---|
| KPI-001 | Cobertura currículo oficial | 100% |
| KPI-002 | Domínio das competências | ≥ 80% por competência |
| KPI-003 | Retenção após 7 dias | ≥ 80% |
| KPI-004 | Retenção após 30 dias | ≥ 75% |
| KPI-005 | Simulados inéditos | ≥ 85% consistente |
| KPI-006 | Aplicação em cenários inéditos | ≥ 80% |
| KPI-007 | Métodos pedagógicos experimentados | ≥ 3 |
| KPI-008 | Evolução perfil | Sustentada por evidências |
| KPI-009 | Ciclos de adaptação | ≥ 3 demonstrados |

Também acompanhar velocidade de aprendizagem, calibração de confiança, eficácia dos métodos e tempo de estudo quando houver dados. Metas experimentais ajustáveis; não são escala oficial Microsoft nem garantia de aprovação.

### Readiness
Critérios iniciais cumulativos: cobertura 100%, menor domínio entre competências ≥80%, retenção D7 ≥80%, simulados inéditos ≥85% com consistência, aplicação ≥80%, compreensão e aplicação demonstradas. Não compensar lacunas com média. Exigir evidências suficientes e variadas; quando faltarem dados, declarar evidência insuficiente em vez de afirmar preparação. D30 permanece indicador de retenção a longo prazo, não bloqueio automático de inscrição na baseline. Quantidade mínima de itens/simulados e rubricas detalhadas ainda precisam ser especificadas na fase de avaliação.

## Maturidade tecnológica
- L0: Individual Agents — agentes operacionais isoladamente.
- L1: Coordinated Agents — troca de informação e workflows coordenados.
- L2: Stateful Agents — memória, recuperação e histórico compartilhados.
- L3: Adaptive Agents — avaliações modificam estratégia automaticamente.
- L4: Proactive Agents — eventos iniciam atividades, revisões e acompanhamento. Meta do MVP.

## Definition of Done — por agente
- [ ] Missão e responsabilidades documentadas.
- [ ] Instruções operacionais configuradas.
- [ ] Ferramentas e permissões definidas.
- [ ] Contratos de entrada e saída definidos.
- [ ] Limites de atuação implementados ou explicitamente documentados.
- [ ] Cenários de sucesso executados.
- [ ] Cenários de falha executados.
- [ ] Critérios de aceitação satisfeitos.
- [ ] Artefatos produzidos e rastreáveis.
- [ ] Limitações conhecidas documentadas.

## Definition of Done — MVP
- [ ] Sete agentes operacionais e validados.
- [ ] Todos os Must implementados.
- [ ] Cenários E2E aplicáveis validados com evidências.
- [ ] Pelo menos um ciclo real de aprendizagem adaptativa com persistência e proatividade.
- [ ] Limitações, falhas e resultados documentados.

A aprovação na AI-901 é resultado pedagógico posterior, não condição de conclusão tecnológica. Metas pedagógicas são acompanhadas durante o experimento F07, sem confundir a conclusão do MVP com a eficácia comprovada.

## Registro de execução (modelo de apoio)
ID do teste | versão do agente | data | cenário/entrada | esperado | observado | evidência | estado (não executado/aprovado/reprovado/bloqueado) | limitações | próxima ação.

## Planejamento de aceitação futura

Este planejamento complementa a baseline aprovada. Os cenários de aceitação em runtime abaixo aguardam execução.

| Cenário | Evidência esperada |
|---|---|
| Incremento atual, AC-002–004 | Completar a verificação da passagem A01→A02, a recuperação no alvo e um caso funcional AI-901 até ao currículo. Adaptar EX-01–EX-15 e o piloto para medir o bruto e a revisão antes da publicação. Registar configurações, digests, limites, decisões e adjudicação independente. O ensaio de uma competência cobre parte de E2E-001. |
| A · Certificação profissional | Comparar “I want to prepare for AI-901” com uma solicitação detalhada equivalente. Avaliar equivalência material da especificação autorizada, das atribuições e da cobertura, além de perguntas necessárias, rastreabilidade e respeito às permissões. Complementa E2E-001 em incremento futuro. |
| B · Exame acadêmico | Usar PDFs, slides e procedimentos fornecidos pelo professor para um cenário de enfermagem. Verificar tópicos, preservação da terminologia e do currículo, pesquisa complementar autorizada e divergências identificadas sem misturar protocolos. Confirmar que ensino e avaliação respeitam o escopo validado e distinguem expectativas do exame de orientação profissional. |
| C · Aprendizagem por referência | Selecionar um livro e edição. Verificar proveniência específica da edição, cobertura do escopo autorizado e complementos compatíveis, com divergências rastreáveis. |

[Especificação e cenários EX](EXTRACT-KNOWLEDGE-SPECIFICATION.md#8-proposed-ac-002-acceptance-plan) · [Avaliação semântica](LLM-OPERATIONS.md#evaluation-and-regression) · [Design da clarificação e governança](LEARNING-GOAL-DESIGN.md)

## Aceitação futura multiaprendiz

Cenários planeados na Action 051.A, com execução pendente. Usar dados sintéticos autorizados para os testes de isolamento e confirmar a fronteira efetiva do ambiente alvo antes de admitir dados privados. [ADR-011](adr/ADR-011.md#openbot-admission-gate-for-private-data) · [Roadmap](ROADMAP.md#action-051a--roadmap-multiaprendiz)

| Cenário | Evidência esperada |
|---|---|
| Dois aprendizes em domínios diferentes | A execução de AI-901 para A e a de enfermagem universitária para B recuperam os objetivos, currículos, avaliações e históricos correspondentes. Os artefactos identificam o aprendiz e o objetivo autorizados. |
| Um aprendiz com vários objetivos | Alternar explicitamente entre dois objetivos conserva os respetivos registos e planos. Perante seleção ambígua, a operação aguarda escolha antes de ler o contexto do objetivo. |
| Adaptação independente da estratégia | Uma avaliação fraca altera a estratégia ou as revisões do aprendiz e objetivo autorizados. A leitura posterior confirma que planos, competências e experimentos dos demais contextos foram preservados. |
| Reutilização autorizada de conhecimento público | Dois contextos autorizados referenciam o mesmo conhecimento validado, com proveniência e aplicabilidade registadas, mantendo independentes os progressos e materiais privados. |
| Isolamento de materiais privados | Um canário sintético privado é acessível apenas no contexto autorizado. Sessões, memória, pesquisa, índices, derivados e resumos do outro aprendiz ficam livres do canário. |
| Prevenção de acesso cruzado | Pedidos com vínculo ausente, revogado ou forjado e tentativas de leitura ou escrita no contexto de outro aprendiz são bloqueados. Verificar o resultado nas ferramentas autorizadas e após retomada. |
| Encaminhamento de mensagens e notificações | Mensagens de remetentes de WhatsApp vinculados entram no contexto correto e as notificações chegam apenas ao destino autorizado. Um remetente desconhecido, vínculo ambíguo ou destino revogado bloqueia o encaminhamento correspondente. |
| Sessões concorrentes | Duas sessões simultâneas, incluindo retomada ou repetição de tarefa, mantêm registos, efeitos e entregas no contexto autorizado de cada aprendiz e objetivo. |

## Action 073 — Fundação de identidade

Actions 071/072/072.A sustentam progresso parcial do pipeline e comunicação staging, com as classes e limites de evidência no [registo de capacidades](PLATFORM-CAPABILITIES.md#actions-071-072-e-072a--consolidação-na-action-073). Recuperação em nova sessão difere de reinício completo. A confirmação visual de mensagens não audita os comandos reportados. AC-002, AC-003 e AC-004 permanecem abertos.

A Action 073 implementa [contratos 0.1.0](../contracts/identity/README.md), dois aprendizes sintéticos e três objetivos. Dez testes offline cobrem autorização válida, ausência/ambiguidade, acesso cruzado, objetivo sem permissão, todos os estados inativos, revogação antes de persistir e reutilização pública com projeção sem identidade do aprendiz. Isto satisfaz a fundação lógica mínima; não fecha a aceitação multiaprendiz em runtime, nem comprova confidencialidade, autenticidade de principal ou eficácia pedagógica. A06 ainda não implementado.

Verificação local em 2026-12-03, baseline `8229ddd43ab22cee5f6d08c87eb8cedf7692ba84`: `.venv/bin/python -m unittest discover -s tests/<suite> -q` passou nas suites identity (10), curriculum (3), review (10), extraction (82) e contracts (47): **152 testes aprovados**. `git diff --check` sem erros. A tentativa inicial com o Python do sistema não tinha `jsonschema`; foi usado o ambiente virtual já existente, sem instalar dependências.

## Action 075 — Diagnóstico independente A06

O [primeiro incremento](A06-INDEPENDENT-DIAGNOSTIC.md) implementa contratos,
instruções, gabarito prévio separado, validação, pontuação, publicação e recuperação
para `synthetic-a` / `ai901-a`. Catorze testes A06 offline passam; o exemplo controlado
dá 3/6, com aprovação A02 **simulada**, cobertura parcial, domínio insuficientemente
estabelecido e retenção não medida. As regressões anteriores também passam.

AC-011 permanece aberto: falta execução independente no OpenBot e avaliação da
qualidade semântica contra critérios preestabelecidos. AC-012 permanece aberto:
perguntas distinguem dimensões de desempenho imediato, mas compreensão versus
memorização não está empiricamente demonstrada e retenção exige avaliação posterior.
AC-002, AC-003 e AC-004 continuam abertos. Nenhum dado real, isolamento efetivo,
perfil A03 ou adaptação de plano é demonstrado por estes testes de software.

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

## Action 086 evidence status

[Reported Actions 082–085 and A03 source increment](A086-INITIAL-LEARNER-PROFILE.md).
These reports are operator-supplied, not independently verified artifacts. Action
084 remains PARTIAL without grade. No acceptance criterion is closed by Action
086, including AC-005 and AC-006. Action 086.A adds 13 passing synthetic regressions; the 191 existing regressions remain passing. Native verification remains pending.

## Action 092 — A05 apenas em código-fonte

Todos os critérios de aceitação permanecem OPEN, incluindo explicitamente AC-009 e
AC-010. Contratos e regressões sintéticas não demonstram ensino nativo, eficácia,
domínio ou retenção. Action 091 é apenas evidência runtime reportada pelo utilizador,
sem auditoria dos artefactos. [Relatório](A092-PERSONALIZED-TUTOR.md).

## Action 097 — análise longitudinal em código-fonte

Contrato A03 0.2.0, regressões offline e guia nativo preparados. Relatos Actions
094–096.A não foram verificados por artefactos; intervenção incompleta e experimento
inevaluável. Todos os critérios abertos permanecem abertos, incluindo AC-005 e
AC-006. [Implementação e limites](A097-LONGITUDINAL-LEARNING-ANALYSIS.md).
Validação offline: 270 testes aprovados (252 anteriores e 18 novos), com
`git diff --check` limpo. Não equivale a aceitação nativa ou pedagógica.

## Action 116 — custódia entre agentes

Separação offline de custódia A06 e validação/publicação A03 com roots próprios,
recibo limitado e projeção autorizada por handoff nativo preparado. Action 115 fica
registada como evidência runtime parcial reportada, sem publicação A03 demonstrada.
Todos os critérios anteriormente abertos continuam abertos. Autenticação contextual,
transferência gerida no alvo, qualidade semântica e confidencialidade efetiva não
foram validadas por esta ação. [Relatório e procedimento](A116-CROSS-AGENT-ARTIFACT-CUSTODY.md).

## Action 126 — reconciliação de entrega

A Action 125 é evidência runtime parcial reportada; a primeira pergunta não foi
alcançada. A correção A00/A05 e a recuperação são verificadas apenas offline,
sem novas operações semânticas nativas. Todos os critérios abertos permanecem
abertos. [Evidência, regressões e limites](A126-TUTOR-DELIVERY-RECONCILIATION.md).
