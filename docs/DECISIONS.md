# Decision Log — Foundation v1.0

Estado: aprovado pelo utilizador durante as sete clarificações; consolidação em 2026-12-01.

| ID | Decisão aprovada | Consequência |
|---|---|---|
| CL-001 | OBJ-001 a OBJ-007 | Objetivos tecnológicos e pedagógicos, AI-901 primeiro |
| CL-002 | Nível 4 — autonomia proativa | Agentes iniciam operações autorizadas, revisões e notificações relevantes |
| CL-003.1 | hybrid | Orquestrador como ponto principal e acesso direto aos especialistas |
| CL-003.2 | adaptive | Rotina segundo disponibilidade, progresso e revisões |
| CL-003.3 | event | Interações proativas quando houver atividade ou revisão relevante, não por frequência fixa |
| CL-003.4 | strict | Feedback exigente, fundamentação e demonstração de domínio |
| CL-003.5 | Matriz de autonomia aprovada | Controle estratégico humano; ver CONSTITUTION.md |
| CL-004.1 | official-first | Prioridade a fontes oficiais, complementos validados |
| CL-004.2 | versioned | Preservar versões e alterações relevantes |
| CL-004.3 | global-contextual | Perfil global; conhecimento contextual por certificação |
| CL-004.4 | full | Fontes, decisões, justificativas, evidências e mudanças relevantes rastreáveis |
| CL-004.5 | experimental | Perfil evolui por experimentos, desempenho, retenção, preferências e feedback |
| CL-004.6 | Propriedade e ciclo de conhecimento aprovados | Artefatos com responsáveis; validação antes de publicação |
| CL-005.1 | combined | Exame, conhecimento duradouro e aplicação profissional |
| CL-005.2 | adaptive-mastery | Progressão por domínio, pré-requisitos e revisões |
| CL-005.3 | mixed | Questões objetivas, abertas, cenários e exercícios práticos |
| CL-005.4 | continuous | Experimentação contínua e uso dos métodos eficazes |
| CL-005.5 | adaptive | Revisões espaçadas ajustadas ao desempenho |
| CL-005.6 | comprehensive | Cobertura, domínio, retenção e simulados inéditos |
| CL-005.7 | hybrid | Explicações em português; terminologia e simulados em inglês |
| CL-005.8 | Ciclo, competências e critérios iniciais aprovados | Ver REQUIREMENTS.md e ACCEPTANCE.md |
| CL-006.1 | seven | Sete papéis separados; sem consolidação de responsabilidades |
| CL-006.2 | hybrid | Coordenação central e colaboração direta autorizada |
| CL-006.3 | bounded | Delegação dentro de domínios e permissões |
| CL-006.4 | event-driven | Fluxos orientados a acontecimentos funcionais |
| CL-006.5 | domain-owner | Especialista decide no domínio; A00 coordena conflitos entre domínios; impasses relevantes ao utilizador |
| CL-006.6 | Contratos, autoridade e proteções aprovados | Ver AGENTS.md e CONSTITUTION.md |
| CL-007.1 | proposed | Escopo MoSCoW MVP-001 a MVP-024 aprovado |
| CL-007.2 | incremental | Implementar e utilizar incrementalmente |
| CL-007.3 | individual-e2e | Testes individuais, integração e E2E |
| CL-007.4 | budget-controlled | Consumo pago apenas dentro de orçamento autorizado; valor pendente F02 |
| CL-007.5 | dual | Sucesso tecnológico e pedagógico independentes |
| CL-007.6 | Indicadores e metas aprovados | Metas iniciais experimentais, não resultados |
| CL-007.7 | AC, E2E e DoD aprovados | Ver ACCEPTANCE.md |

## Action 047

OD-001–OD-006 estão aprovadas na baseline `ceaf95db458ae9d379748c912a5813403cd2abc7`. KD-001–KD-006 e DR-001–DR-004 seguem em vigor. [Decisões de implementação](EXTRACT-KNOWLEDGE-SPECIFICATION.md#10-approved-implementation-decisions)

## Action 051.A

O operador aprovou o suporte a múltiplos aprendizes, com identidade, objetivos, autorizações e dados de aprendizagem próprios. Em CL-004.3, o perfil global abrange o mesmo aprendiz, com uso de contexto entre objetivos sujeito à autorização. Os sete papéis e as suas autoridades mantêm-se. A confidencialidade efetiva é condição para admitir dados privados. [ADR-011](adr/ADR-011.md)

## Action 060

O operador aprovou a execução nativa, contas e modelos autorizados, código mínimo, responsabilidades separadas e robustez progressiva. OD-005 é substituída no percurso ativo pela validação de fidelidade e correção técnica por A02 antes da publicação, com verificação independente adicional quando exigida pelo risco. OD-001–004 e OD-006, KD-001–006 e DR-001–004 continuam a reger os controlos de aquisição, retenção, identidade, execução limitada, persistência e avaliação. O perfil de execução semântica v0.1.0 fica adiado e preservado. AC-002 permanece aberto. [ADR-012](adr/ADR-012.md) · [Roadmap](ROADMAP.md#action-060--sequência-do-mvp)

## Decisões em aberto
- F02: identificação exata do OpenBot, versão, ambiente de execução, modelos/provedores, orçamento mensal, capacidades nativas e lacunas, limites concretos de execução e canais de notificações.
- F03 em diante: contratos técnicos, formatos de dados, armazenamento, mecanismos de integração, critérios operacionais detalhados e corpus vigente da AI-901.
- Multiaprendiz: especificar os contratos de identidade e propriedade; decidir a topologia de runtime e a implementação de armazenamento com evidência das fronteiras efetivas de acesso. [Roadmap multiaprendiz](ROADMAP.md#action-051a--roadmap-multiaprendiz)

## Controle de mudanças
Manter ID, decisão anterior, proposta, motivação/evidência, impacto, responsável e estado. Mudanças de objetivo, governança, orçamento autorizado e escopo aprovado exigem aprovação humana. Ajustes pedagógicos e operacionais dentro das permissões podem ser autônomos e rastreáveis.
