# Atlas Knowledge (ALAS)

Sistema multiagente de aprendizagem adaptativa. Primeiro caso de uso: preparação para a certificação Microsoft AI-901.

A release Atlas Knowledge v0.2.0 inclui discover-sources v0.2.0 e Research Contract v1.1.0, com implementação e aceitação no escopo do FIX-002 concluídas. O runtime observado foi OpenBot 0.81.3. As permissões reportadas e as limitações da release constam do [registo de aceitação](docs/FIX-002-RELEASE-ACCEPTANCE.md). O manifesto versionado do A01 preserva o estado anterior à promoção.

A Action 060 aprovou a execução nativa no OpenBot e a revisão de fidelidade e correção técnica por A02. A Action 064 implementou extract-knowledge v0.2.0 em código-fonte com testes determinísticos offline. A Action 068 reportou a passagem A01→A02 em Atlas Lab. A Action 069 implementou a publicação de uma unidade aprovada e o currículo com cobertura parcial para um recorte AI-901. A extração v0.1.0 fica preservada como perfil histórico. AC-002, AC-003 e AC-004 permanecem abertos para validação no OpenBot e avaliação empírica com adjudicação independente. [Contrato do bruto](contracts/extraction/RAW.md) · [ADR-012](docs/adr/ADR-012.md) · [Contratos de publicação e currículo](contracts/curriculum/README.md) · [Plano de aceitação](docs/EXTRACT-KNOWLEDGE-ACCEPTANCE.md)

A Action 066 implementou `validate-knowledge` v0.1.0 para a revisão de um candidato autorizado por A02, com juízos separados de fidelidade e correção técnica. O perfil regista a decisão para a versão exata e foi testado offline. [Contrato de revisão](contracts/review/README.md)

## Documentação
- [Roadmap](docs/ROADMAP.md)
- [Constitution](docs/CONSTITUTION.md)
- [Requisitos](docs/REQUIREMENTS.md)
- [Decisões funcionais](docs/DECISIONS.md)
- [Papéis e responsabilidades](docs/AGENTS.md)
- [Critérios de aceitação](docs/ACCEPTANCE.md)
- [Aceitação da release FIX-002](docs/FIX-002-RELEASE-ACCEPTANCE.md)
- [Dívida técnica](docs/TECHNICAL-DEBT.md)
- [Propostas arquiteturais](docs/adr/README.md)

## Estrutura
`agents/` contém definições versionáveis. `tests/` contém cenários e evidências sanitizadas. `contracts/`, `workflows/` e `scripts/` serão preenchidos incrementalmente.

A configuração do agente e da Skill deve ser exportada da instalação real. A promoção de v0.2.0 usou o mecanismo nativo do OpenBot. O deployment continua manual. Não versionar credenciais, memórias, conversas, catálogos reais, avaliações pessoais nem arquivos internos de runtime.

**Action 075 — A06** · Diagnóstico independente inicial implementado em código-fonte
para `synthetic-a` / `ai901-a`, com gabarito prévio separado, contratos 0.1.0,
CLI de passagem nativa, exemplo sintético e regressões offline. A fixture cobre
apenas reconhecimento/transcrição; síntese permanece não avaliada. Execução
semântica OpenBot e confidencialidade não demonstradas. AC-002/003/004/011/012
continuam abertos. [Relatório](docs/A06-INDEPENDENT-DIAGNOSTIC.md) ·
[Contratos](contracts/assessment/README.md)

**Action 089 — A04** · Plano inicial com orçamento explícito, um experimento
provisório e handoff LearningPlanUpdated 0.1.0 em código-fonte.
[Contrato](contracts/learning_plan/README.md) ·
[Relatório](docs/A089-INITIAL-LEARNING-PLAN.md) ·
[Guia nativo](agents/a04-learning-strategist/skills/plan-learning/EXECUTION.md).
Todos os critérios de aceitação permanecem abertos, incluindo AC-007 e AC-008.

**Action 106 — A06 prospectivo** · Assessment 0.4.0, membership 0.1.0 e receipt
imutável para critérios selecionados antes de respostas, com autorização própria
vinculada ao plano adaptativo exato. Correção independente e compatibilidade
histórica preservadas. [Implementação e limites](docs/A106-PROSPECTIVE-ASSESSMENT.md)
· [Guia nativo preparado](agents/a06-independent-assessor/skills/diagnose-competency/PROSPECTIVE-EXECUTION.md).
Todos os critérios de aceitação permanecem abertos; sem execução nativa.

Action 109: [avaliação prospectiva direcionada pela evidência](docs/A109-EVIDENCE-DRIVEN-ASSESSMENT.md),
perfil opt-in 0.5.0. Históricos preservados; implementação offline, sem execução nativa.

Action 114: [análise prospectiva A03 0.3.0](docs/A114-PROSPECTIVE-LEARNING-ANALYSIS.md)
separa métrica congelada, avaliabilidade e limites causais. Implementação opt-in
com testes offline; Action 113 preservada como evidência runtime parcial reportada.
Sem execução/deployment nativo; todos os critérios abertos permanecem abertos.

Action 116 separa custódia A06 de interpretação/publicação A03 entre workspaces.
Recibo 0.1.0 e perfil opt-in 0.4.0 usam handoff nativo de evidência autorizada,
sem copiar gabaritos nem alargar permissões. [Investigação, implementação e guia](docs/A116-CROSS-AGENT-ARTIFACT-CUSTODY.md).

Action 118: [planeamento adaptativo contínuo A04 0.3.0](docs/A118-CONTINUOUS-ADAPTIVE-PLANNING.md),
custódia A03→A04 e pacote assíncrono ligado ao digest. Sem execução nativa;
Action 117 preservada como evidência reportada, sem provar eficácia. Todos os AC abertos permanecem abertos.
