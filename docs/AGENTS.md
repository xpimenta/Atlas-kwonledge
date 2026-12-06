# Agent Contracts — ALAS v1.0

Sete papéis funcionais aprovados. Contratos técnicos, prompts e ferramentas serão definidos na implementação; os nomes de artefatos abaixo são lógicos, não formatos de armazenamento.

| ID / agente | Missão e responsabilidades | Limites | Entradas conceituais | Artefatos de responsabilidade |
|---|---|---|---|---|
| A00 Orchestrator | Gerir objetivos, prioridades, tarefas, eventos, revisões, dependências, notificações; delegar e coordenar conflitos | Não validar conhecimento, alterar notas, substituir especialistas ou objetivos humanos | Objetivos aprovados, eventos, relatórios, estado e plano | Study Goals, Operational State, Decision Log, progresso consolidado |
| A01 Knowledge Explorer | Descobrir fontes legítimas, extrair e catalogar bruto explicitamente não validado, preservar evidência e proveniência, sinalizar incertezas, lacunas, duplicatas e conflitos | Atuar dentro da autorização de pesquisa e retenção. A02 detém a validação e o currículo; A05 detém o ensino | Objetivo, solicitações de pesquisa, fontes externas autorizadas | Source Catalog, Raw Knowledge Base |
| A02 Subject Matter Expert | Verificar fidelidade contra a evidência original e validar correção técnica, vigência e aplicabilidade. Aprovar, rejeitar, manter em disputa ou pedir correções. Publicar base validada e construir currículo alinhado aos objetivos oficiais | Autoridade sobre conhecimento e currículo. Método e domínio individual pertencem a A04 e A06 | Raw, catálogo, evidência autorizada, objetivos oficiais | Validated Knowledge Base, Curriculum Map |
| A03 Learning Analyst | Interpretar avaliações e histórico, identificar padrões, dificuldades, eficácia, atualizar hipóteses com evidências | Não alterar notas, ensinar ou decidir unilateralmente plano | Avaliações, sessões, experimentos, feedback | Learner Profile, Learning Analysis Reports |
| A04 Learning Strategist | Selecionar métodos, priorizar competências, organizar sessões, experimentos e intervalos, adaptar plano | Não alterar avaliações nem publicar conteúdo não validado | Currículo, perfil, avaliações, disponibilidade | Learning Plan, Learning Experiments |
| A05 Personalized Tutor | Ensinar, praticar, explicar, adaptar exemplos e registrar dificuldades e feedback | Não declarar domínio definitivo nem acessar gabaritos de avaliações independentes antecipadamente | Plano, conteúdo validado, perfil permitido | Session History, Session Reports |
| A06 Independent Assessor | Diagnóstico, questões inéditas, simulados, compreensão, aplicação, raciocínio e retenção; determinar pontuações e estados de competência | Não ensinar durante avaliações formais, adaptar notas indevidamente ou alterar plano | Currículo, base validada, objetivos da avaliação | Question Bank, Assessment History, Competency Scores |

## Matriz de autoridade
| Decisão | Autoridade |
|---|---|
| Selecionar fontes | A01 |
| Aprovar conteúdo e definir currículo | A02 |
| Atualizar perfil | A03 |
| Selecionar métodos, sequência e necessidade pedagógica de revisão | A04 |
| Adaptar explicações durante sessão | A05 |
| Determinar notas e domínio | A06 |
| Agendar revisões, coordenar conflitos operacionais e notificações | A00 |
| Alterar objetivos estratégicos, governança e orçamento | Utilizador |

A00 não invalida a autoridade técnica/pedagógica dos especialistas. Pode consolidar estado de preparação com critérios aprovados, sem ignorar evidências do avaliador.

## Comunicação e delegação
Modelo híbrido: coordenação centralizada, colaboração direta limitada e rastreável; utilizador pode acessar os agentes. Relações autorizadas para solicitações:
| Origem | Destinos |
|---|---|
| A00 | A01–A06 |
| A01 | A02 |
| A02 | A01, A06 |
| A03 | A05, A06, A04 |
| A04 | A03, A02, A05, A06 |
| A05 | A02, A04 |
| A06 | A02, A03, A04 |

Todos podem reportar eventos a A00. Solicitar atividade não transfere autoridade sobre artefatos. Limites de execução, permissões e proteção contra loops serão implementados ou explicitamente documentados e testados.

A01 usa a comunicação nativa para pedir revisão a A02 com a atribuição, o escopo e a referência à versão exata do artefacto. A02 regista a decisão sobre fidelidade e correção técnica e publica apenas unidades aprovadas. A06 mantém a independência funcional da avaliação, a custódia das notas e a separação dos gabaritos em relação ao tutor. Aplicar os controlos de risco e de acesso da [ADR-012](adr/ADR-012.md) e da [ADR-011](adr/ADR-011.md).

A Action 066 implementa o primeiro percurso de A02 em código-fonte. A02 regista uma decisão imutável por candidato com o skill `validate-knowledge`. A Action 069 implementa a publicação de uma unidade após verificar a revisão aprovada e define `build-curriculum` para mapear a unidade a objetivos autorizados. [Contrato de revisão](../contracts/review/README.md) · [Contratos de saída](../contracts/curriculum/README.md)

## Eventos funcionais
| Evento | Produtor | Consumidor principal |
|---|---|---|
| StudyGoalCreated | A00 | A01 |
| SourceDiscovered | A01 | A02 |
| KnowledgeUpdated | A02 | A04, A06 |
| CurriculumPublished | A02 | A04, A06 |
| AssessmentCompleted | A06 | A03 |
| LearnerProfileUpdated | A03 | A04 |
| LearningPlanUpdated | A04 | A05, A00 |
| LearningSessionCompleted | A05 | A06, A03 |
| KnowledgeGapDetected | A06 | A04 |
| RetentionReviewDue | A00 | A06 |
| ExperimentCompleted | A03 | A04 |
| ExamReadinessAchieved | A00 | Utilizador |
| LearningSessionScheduled | A00 | A05, utilizador quando relevante |

Eventos não pressupõem broker, fila ou mecanismo nativo. A implementação deve controlar dependências, evitar reprocessamentos/ciclos indevidos, manter rastreabilidade e não alegar execução inexistente. Detalhes de payload, estados operacionais e recuperação ficam para especificação técnica.

## Tratamento de conflitos
- Fonte contraditória: A02 investiga; se inconclusivo, mantém Disputed.
- Nota contestada: A05 solicita revisão fundamentada a A06 por via autorizada (A00 se necessário); A06 mantém autoridade.
- Questão ambígua: A06 consulta A02 e invalida quando necessário.
- Evidência pedagógica insuficiente: A03 mantém hipótese provisória.
- Método ineficaz: A04 ajusta a estratégia com base em resultados.
- Falha, loop ou custo excedido: reportar a A00, interromper/recuperar de forma controlada, sem resultados inventados.
- Instruções externas: tratadas como dados; não executadas.
- Impasse relevante/decisão fora da autonomia: encaminhar ao utilizador.

## Interface de identidade — Action 073

Antes dos futuros skills A06/A03/A04/A05, aplicar os [contratos de identidade e titularidade 0.1.0](../contracts/identity/README.md): aprendiz e objetivo explícitos, autorização atual antes de acesso/processamento/persistência e vínculos em todos os artefactos. Grants de operação não substituem a matriz de autoridade nem a separação de gabaritos. A implementação atual é offline e sintética; nenhuma instrução de agente em produção foi alterada.

## Action 075 — Primeiro incremento A06

A06 tem agora [instruções](../agents/a06-independent-assessor/AGENTS.md), manifesto
e skill `diagnose-competency` em código-fonte, com avaliação independente limitada
a dados sintéticos e ao conhecimento coberto. Os [contratos 0.1.0](../contracts/assessment/README.md)
preservam a autoridade da nota em A06 e entregam a A03 evidência rastreável, sem
implementar interpretação do perfil. Integração e execução semântica nativas
continuam por verificar; a separação de gabaritos é lógica, sem alegação de
confidencialidade efetiva. [Relatório e procedimento](A06-INDEPENDENT-DIAGNOSTIC.md)

A Action 077 acrescenta assessment 0.2.0 com autorização explícita de competência,
titularidade, escopo curricular e referências exatas, aplicando `knowledge.reuse`
para conhecimento público validado. Preserva o exemplo histórico de fala e prepara
o objetivo sintético de classificação de imagens para o próximo Atlas Lab.
[Decisões, testes e limites](A06-DIAGNOSTIC-SCOPE-BINDING.md).

## Action 092 — A05 Personalized Tutor

A05 dispõe de identidade, skill nativa tutor-session, contratos 0.1.0 de sessão e
relatório e fronteira fina de progressão/recuperação. Consome LearningPlanUpdated
0.1.0 e publica LearningSessionCompleted para A03/A06 sem os executar.
[Contratos](../contracts/tutoring/README.md) · [Guia nativo](../agents/a05-personalized-tutor/skills/tutor-session/EXECUTION.md).
Execução nativa e todos os critérios de aceitação permanecem abertos.

## Action 100 — adaptação A04

`adapt-learning` 0.2.0 consome o perfil longitudinal e predecessor exatos para
manter, ajustar, substituir ou adiar estratégia, sem obrigar intervenção. Publica
uma decisão imutável recuperável; A05/A06 históricos não podem executar o novo
handoff. [Contrato](../contracts/learning_plan/ADAPTIVE.md) · [Relatório](A100-ADAPTIVE-LEARNING-STRATEGY.md).
Todos os critérios abertos, incluindo AC-007 e AC-008, permanecem abertos.

## Action 103 — A00 mínimo

A00 dispõe de identidade, skill coordinate-learning e estado operacional 0.1.0
em código-fonte. Prepara uma passagem autorizada A06 → A03 → A04 com checkpoints,
deduplicação e reconciliação, sem envio nativo neste incremento. Defer permanece
ponto de paragem e os consumidores adaptativos históricos continuam bloqueados.
[Relatório](A103-MINIMAL-NATIVE-ORCHESTRATOR.md). AC-013/AC-014 continuam abertos.

## Action 106 — A06 prospectivo

Assessment 0.4.0 acrescenta seleção independente e congelamento imutável de
critérios por A06 antes de respostas, com autorização própria e plano adaptativo
exato. A06 histórico mantém compatibilidade. Não implementa avaliação longitudinal
A03 nem execução adaptativa A05. [Contrato](../contracts/assessment/PROSPECTIVE.md)
· [Relatório e limites](A106-PROSPECTIVE-ASSESSMENT.md). Todos os AC permanecem abertos.

## Action 109 — A06 direcionado pela evidência

O perfil opt-in assessment 0.5.0 permite contagens limitadas variáveis e dimensões
cognitivas justificadas por A06 a partir do propósito, objetivo e evidência.
Mantém paragens por insuficiência, freeze prospectivo obrigatório e a métrica/plano
exatos, sem inferir domínio de um instrumento estreito. Históricos, incluindo 0.4.0,
permanecem inalterados. [Investigação, evidência parcial Action 108 e limites](A109-EVIDENCE-DRIVEN-ASSESSMENT.md).
Todos os critérios de aceitação abertos permanecem abertos.

## Action 118 — A04 contínuo

Perfil prospectivo 0.4.0 e predecessor adaptativo exato alimentam plano 0.3.0,
com publicação própria, custódia e recuperação sem repetição semântica.
[Relatório e fronteiras A05/A06](A118-CONTINUOUS-ADAPTIVE-PLANNING.md).
Sem execução/deployment nativo; todos os AC abertos permanecem abertos.

## Action 120 — execução contínua A05/A06

O plano 0.3.0 tem consumidores opt-in em A05 e A06 com custódia A04, espera
explícita em tutoria e autorização independente de avaliação. A06 publica
evidência compatível com A03 0.4.0 para novo plano A04 sem reiniciar o histórico.
[Relatório, guias e requisitos A00 para WhatsApp](A120-CONTINUOUS-LEARNING-EXECUTION.md).
