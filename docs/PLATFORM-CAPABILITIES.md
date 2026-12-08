# OpenBot platform capabilities

## Evidence and scope

The Atlas Lab supplied reports from isolated OpenBot experiments. POC-OB-002 and POC-OB-003 are summarized from the experiment records and capability references in openbot-engineering v0.2.0. The reports did not supply separate observation dates for these experiments. The observations below carry the status **experimentally reported**. The report's underlying files, hashes, tool traces and runtime state have not been independently reviewed for this record. Public OpenBot v0.81.3 source was reviewed separately for the documented native package and revision mechanisms. That review establishes upstream behavior described in the source. It does not verify results from the Lab or the effective configuration of the Explorer. [Versioned architecture](https://github.com/nightly-labs/openbot/blob/v0.81.3/docs/architecture/skills-and-plugins.md) · [Versioned tool definitions](https://github.com/nightly-labs/openbot/blob/v0.81.3/src/backend/agent/skill-tools.ts)

## POC-OB-001 — Native skills and scripts

| Capability | Experimentally reported result |
|---|---|
| Native packaging | A skill containing multiple files and nested directories was registered. Native revision 2 was observed. |
| Installed copies | Supporting files appeared under both `.agents/skills` and `.claude/skills`. SHA-256 hashes matched across the installed copies. |
| Script execution | Python scripts executed successfully from an installed skill with the host's system Python 3.9.6. |
| JSON persistence | An artifact was written and read back. A simple collision rejected overwriting the existing artifact. |
| Default Python environment | `jsonschema` and `referencing` were absent. |
| Native tool observability | Native tool-call identifiers and precise call start and completion times were unavailable in the observed telemetry. |

The simple collision check covers the original probe. Actions 035–038 subsequently reported installed FIX-002 staging, concurrent publication and promotion results. See the [release acceptance record](FIX-002-RELEASE-ACCEPTANCE.md).

## LIM-OB-001 — Python dependency management

The reported system Python could execute scripts, but lacked the dependencies required by the deterministic contract validator. Prefer an isolated Python virtual environment with the repository's pinned dependency input. POC-OB-002 reports successful isolated provisioning in Atlas Lab. Action 038 subsequently reported successful locked provisioning and installed CLI smoke tests on A01. [Deployment guide](DISCOVER-SOURCES-DEPLOYMENT.md)

## LIM-OB-002 — Limited native observability

The Lab did not observe native call identifiers or precise call timestamps. Script-generated execution timestamps describe script-observed events. Native attempt records require actual attributable tool identity, timing and outcome. Record only calls for which those fields can be observed. Use `partial` when some attempts can be recorded, `unavailable` when none can, and `complete` only with evidence of full coverage. Explain incomplete coverage in sanitized limitations. Confirm supported telemetry in POC-OB-010. [Research Contract](../contracts/research/README.md)

## POC-OB-002 — Isolated dependencies and native skill revision

Atlas Lab reported successful installation of `jsonschema[format-nongpl]==4.25.1` in a workspace virtual environment, a successful `pip check` and execution of the installed probe with validation and artifact read-back. The native skill advanced from revision 2 to 3 while retaining its identifier and active status. These results cover the Lab probe and its configuration. Actions 035–038 subsequently reported those deployment outcomes for the reviewed FIX-002 bundle under separate staging and promotion identities.

**LIM-OB-003 — Dependency reproducibility.** The earlier probe used a direct pin. FIX-002 addresses this limitation for CPython 3.9.6 on macOS arm64 with a resolved, hashed lock. Atlas Lab reported hash-enforced installation of all 20 dependencies. Other targets require their own locks or verification.

## POC-OB-003 — Workspace-only filesystem access

Atlas Lab reported that, on macOS with **Workspace only** selected and Seatbelt reported, the authorized synthetic external canary was readable through direct access, a symbolic link and relative path traversal. The external write attempt was denied. These observations apply to the tested fixture, paths and configuration. The exact runtime version was not independently verified.

**LIM-OB-004 — Workspace-only Read Exposure.** Assess filesystem confidentiality separately from write isolation. The reported denial covers one external write attempt, while the successful reads demonstrate that Workspace only is insufficient as a confidentiality boundary. Confirm effective settings on A01 and use explicitly authorized synthetic canaries, least privilege and controlled data in experimental deployments. Preserve application-level path validation and secure persistence regardless of runtime policy. If the deployment requires filesystem confidentiality, independently establish and verify a boundary that enforces it. [Deployment guide](DISCOVER-SOURCES-DEPLOYMENT.md)

## Actions 035–040 — FIX-002 deployment and acceptance

The [Action 041 record](FIX-002-RELEASE-ACCEPTANCE.md) consolidates operator-provided and agent-reported observations from Atlas Lab and Atlas Explorer without independent audit. Individual observation dates were not supplied.

**LIM-OB-005 — Shared native skill lifecycle.** Independent revision behavior across agents using the same native skill identity remains unverified. Separate native identities demonstrated a viable staging strategy: the Lab staging identity stayed at revision 1 while Explorer retained the canonical identity and advanced from revision 2 to 3. Explicitly transfer staging integrity, validation and promotion evidence across agents. POC-OB-002 remains open for shared-identity revision behavior.

Explorer's synthetic external canary read and denied write provide another scoped observation for LIM-OB-004. Workspace only remains insufficient as a confidentiality boundary. Runtime metadata did not expose the operator-confirmed local scripts setting. The functional research run reported partial attempt observability under LIM-OB-002. Synthetic partial and unavailable observability passed in Lab.

## Actions 062–063 — Execução nativa e revisão a jusante

**Evidência experimental reportada.** Resumo do operador consolidado na Action 063 em 2026-12-02 no POC-OB-012 da skill global openbot-engineering v0.6.0. A versão exata do OpenBot, o provedor, a configuração do host e as datas individuais do ensaio ficaram por identificar. Os artefactos, logs e dados de faturação originais aguardam verificação independente.

- O Atlas Lab reportou a execução de `openbot.start_task` a partir da conversa principal e rejeição de tentativas em conversas laterais na configuração ensaiada. Criação da tarefa, execução e acesso ao artefacto são observações distintas. A execução temporária com `collaboration.spawn_agent` foi observada noutro runtime de colaboração.
- Sessões de tarefa separadas acederam a artefactos persistidos. A revisão a jusante detetou um candidato deliberadamente defeituoso, identificou e corrigiu referências de evidência incorretas e persistiu resultados estruturados verificados por leitura de retorno e hashes.
- A Action 064 usa referências calculadas a partir de citações exatas da captura. Cobertura semântica, repetição da entrega e recuperação da revisão em nova sessão continuam por verificar. A autorização de despesa regista um limite. O custo incremental real do ensaio anterior requer telemetria de faturação. [ADR-012](adr/ADR-012.md) · [Contrato do bruto](../contracts/extraction/RAW.md)

A atualização global concluída na Action 063 registou CAP-OB-012–014, LIM-OB-006–007 e orientações de workflows, avaliação de engenharia e observabilidade no changelog v0.6.0.

## Action 068 · Skills versionadas no Atlas Lab

Evidência reportada pelo operador, registada em 2026-12-03. A configuração exata, os logs e os artefactos aguardam verificação independente. O ensaio reportou descoberta e extração nativas com quatro candidatos brutos, uma aprovação real e `correction_required` num caso sintético defeituoso separado. A recuperação da revisão num novo processo CLI dispensou outro turno semântico. Continuam por testar a entrega nativa duplicada, a nova sessão OpenBot, a integração persistente entre agentes e a verificação completa do lock de dependências. A Action 069 acrescenta regressões offline para os contratos de publicação e currículo. [Relato e aceitação no projeto](EXTRACT-KNOWLEDGE-ACCEPTANCE.md#action-068--execução-reportada-no-atlas-lab)

## Experimental roadmap

| Experiment | Status | Evidence to collect |
|---|---|---|
| POC-OB-001 — Native skills and scripts | Experimentally reported | Registration, native revision, installed copies, hashes, Python invocation and basic artifact I/O. |
| POC-OB-002 — Isolated dependencies and native skill revision | Experimentally reported | Locked target provisioning and installed hashes reported for FIX-002. Verify shared-identity revision behavior and exercise rollback separately. |
| POC-OB-003 — Filesystem isolation and permissions | Experimentally reported | A01 synthetic external read and denied write reported. Verify any stronger isolation boundary independently. |
| POC-OB-004 — Persistence and session recovery | Partially reported | FIX-002 read-back, Lab concurrency and fresh-session recovery reported. Full restart and interruption recovery remain open. |
| POC-OB-005 — Inter-agent communication | Planned | Authorized delivery, acknowledgement and handling of failed delivery. |
| POC-OB-006 — Shared workspace and artifact transfer | Planned | Approved shared access, integrity and artifact provenance across agents. |
| POC-OB-007 — Workflows and delegation | Planned | Delegation boundaries, prevention of duplicate effects and failure handling. |
| POC-OB-008 — Routines and proactivity | Planned | Authorized triggers, schedules and visible outcomes. |
| POC-OB-009 — Tables | Planned | Native table availability, supported operations and access boundaries. |
| POC-OB-010 — Observability and context engineering | Planned | Native and script evidence boundaries, available attempt fields and context behavior across sessions. |

## Actions 071, 072 e 072.A — consolidação na Action 073

Fonte: relato e descrição de screenshots fornecidos pelo operador em 2026-12-03; esta ação não executou experiências nem voltou a inspecionar o OpenBot.

| Classe de evidência | Resultado e limite |
|---|---|
| UI diretamente observada pelo operador | Screenshots confirmaram visualmente a passagem A01 Staging→A02 Staging, resposta e identidades correspondentes. A inspeção nativa de histórico devolveu “This thread is not available.” |
| Execução reportada | Action 071: recuperação de revisão aprovada em sessão OpenBot nova, publicação/verificação de uma unidade validada e mapa AI-901 parcial, com recuperação determinística sem novo turno semântico. Actions 072/072.A: identidades staging persistentes; A02 reportou acesso aos artefactos, SHA-256, candidato/revisão correspondentes e recuperação da aprovação sem reavaliação semântica. Comandos subjacentes não auditados independentemente. Nenhum skill instalado nos dois agentes staging. |
| Artefactos verificados independentemente | Nenhum novo artefacto de runtime foi auditado nesta Action 073. Os contratos e testes locais são evidência offline distinta dos relatos nativos. |
| Por testar | Entrega duplicada nativa, reinício completo, confidencialidade efetiva e integração dos skills nas identidades staging. |

O Trace UI expôs duração, tokens, cached input, chamadas de modelo/ferramenta, erros e custo apresentado. Um trace observado mostrou 8 s, 13,1K tokens, 67,3K cached input, duas chamadas de modelo, duas de ferramenta, zero erros e USD 0,02 apresentados. A relação com faturação incremental permanece não verificada; não extrapolar para o workflow completo. POC-OB-004–006 têm evidência parcial reportada adicional; as linhas históricas “Planned” acima descrevem o estado anterior, não aceitação completa atual. [Aceitação](ACCEPTANCE.md#action-073--fundação-de-identidade)

## Action 088 — evidência A03 reportada na Action 089

Fonte: brief do utilizador, registado em 2026-12-03; ambiente nativo reportado,
versão/provider não fornecidos, sem auditoria independente ou acesso a artefactos.
Primeiro perfil A03 concluído, preservando o diagnóstico sintético Action 085
(2/2 recordação, 1/2 compreensão, 0/2 aplicação, 3/6 total), com hipótese provisória
sobre classificação versus geração de imagens. Não demonstra preferências, eficácia,
retenção nem cobertura integral. [Registo e limites](A089-INITIAL-LEARNING-PLAN.md).
A04 permanece apenas preparado em código-fonte; todos os AC continuam abertos.

## Action 091 — plano A04 reportado na Action 092

Fonte: brief do utilizador em 2026-12-03; ambiente Atlas Lab nativo reportado,
versão/provider não especificados, sem acesso aos artefactos ou auditoria independente.
Primeiro plano A04 nativo concluído: sessão sintética autorizada de 15 minutos,
exemplos resolvidos, explicações guiadas e prática de seleção de categorias.
Hipótese pedagógica provisória; critério prospetivo >=75% dos critérios aplicáveis
numa avaliação independente posterior. Nenhuma sessão de aprendizagem executada.
Este relato atualiza o estado histórico de A04 acima; não demonstra funcionamento A05.
[Implementação, limites e próximo ensaio](A092-PERSONALIZED-TUTOR.md).

## Actions 094–096.A — relato consolidado na Action 097

Fonte: brief do utilizador em 2026-12-05; datas de execução, versão/provider e
artefactos não fornecidos/auditados. Action 094 sem resultado especificado; Action
095 interrompida após 2/4 atividades; Action 096 parada antes da geração por
novidade; Action 096.A avaliação sintética posterior 6/6 (inicial Action 085: 3/6).
Intervenção incompleta, comparabilidade/independência limitadas e experimento
inevaluável por pertença ambígua dos critérios. Acesso a respostas anteriores após
congelamento e grading isolado são relatos procedimentais, não conteúdo de
artefactos verificado. Nenhuma aceitação, eficácia ou aprendizagem real demonstrada.
[Registo, limites e guia](A097-LONGITUDINAL-LEARNING-ANALYSIS.md).

## Action 102 — relato consolidado na Action 103

Brief do utilizador, registado em 2026-12-06; versão/provider/data efetiva não
fornecidos, sem acesso a artefactos ou auditoria independente. Primeiro ciclo
manual sintético exerceu os seis especialistas. A04 publicou defer sem intervenção;
experimento anterior continua inevaluável. Não demonstra orquestração A00 nativa,
entrega garantida ou recuperação. [Registo e limites](A103-MINIMAL-NATIVE-ORCHESTRATOR.md).

## Action 105 — relato registado na Action 106

Fonte: brief do utilizador em 2026-12-06. Ambiente laboratorial nativo com agentes
persistentes; versão/provider e data efetiva de execução não fornecidos. Logs e
artefactos não inspecionados independentemente; nenhum acesso ao Atlas Lab nesta
Action. A00 coordenou A06 → A03 → A04 com dois handoffs especializados verificados
segundo o relato. Perfil e plano históricos recuperados sem nova semântica. A04
falhou inicialmente por dependências transitivas ausentes no workspace isolado;
a autorização da raiz original de artefactos resolveu o acesso. Checkpoint final
revision 8 recuperado num processo novo; reconciliação manual necessária.
SHA-256 reportado: `a24f46c4f50c40040577deb9c518bfd1623d0137590d18fbe3dd29862460540f`.

Estado: evidência operacional **reportada**, não auditoria nem reprodução. Amplia
o relato da Action 102 para coordenação nativa limitada; não prova entrega
exactly-once, recuperação autónoma, confidencialidade ou portabilidade entre
providers. Preflight agora exige raiz autorizada e cadeia transitiva completa.
[Guia atualizado](../agents/a00-orchestrator/skills/coordinate-learning/EXECUTION.md)
· [Integração prospectiva](A106-PROSPECTIVE-ASSESSMENT.md).

## Action 117 — evidência reportada em Action 118

O operador reporta custódia A06, cinco lotes geridos, 46 documentos verificados,
registry sintético autorizado, um turno assíncrono A03, perfil 0.4.0 e recuperação
sem repetição. Métrica 1/1, procedimento unevaluable, hipótese inconclusive.
Sem auditoria independente nem promoção de confidencialidade/validade.
[Contexto e limites](A118-CONTINUOUS-ADAPTIVE-PLANNING.md).

## Action 119 — publicação contínua reportada

O operador reportou transferência nativa A03→A04 de 48 documentos em cinco
lotes, uma tarefa de planeamento e recuperação de plano 0.3.0 em processo novo.
A publicação inicial foi rejeitada e dois ponteiros exigiram reconciliação
manual autorizada. A decisão foi defer, sem intervenção e com hipótese
inconclusiva. O registo inclui os limites da evidência reportada e a
compatibilidade offline subsequente. [Action 120](A120-CONTINUOUS-LEARNING-EXECUTION.md)

## Action 122 — entrada conversacional WhatsApp

A Action 121 fica registada como evidência parcial reportada. A interface pública
do agente na versão instalada ainda precisa de demonstrar associação por ID,
confirmação do envio e retoma do checkpoint por evento autenticado. A consulta
upstream estabelece a forma do evento interno e as limitações de confirmação,
enquanto a Action 122 verifica os contratos apenas offline.
[Investigação e limites](A122-MVP-LEARNING-ORCHESTRATION.md)

## Action 125 — evidência parcial reportada na Action 126

Fonte: brief do utilizador, 2026-12-08; ambiente runtime reportado, versão/provider
não fornecidos, sem inspeção independente dos artefactos. A execução parou antes
da primeira pergunta ao aprendiz. A dependência circular A00/A05 foi confirmada
na ordem dos contratos e corrigida offline; não há nova evidência de entrega
nativa, aprendizagem ou recuperação no runtime. Artefactos e interrupção 125
preservados. [Correção, limites e avaliação de reutilização](A126-TUTOR-DELIVERY-RECONCILIATION.md).
