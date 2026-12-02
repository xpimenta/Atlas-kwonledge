# Functional Requirements — ALAS v1.0

## Escopo MoSCoW aprovado
| ID | Funcionalidade | Prioridade |
|---|---|---|
| MVP-001 | Sete agentes com responsabilidades independentes | Must |
| MVP-002 | Pesquisa autônoma de fontes externas | Must |
| MVP-003 | Extração e catalogação de conhecimento | Must |
| MVP-004 | Validação técnica do conhecimento | Must |
| MVP-005 | Construção do currículo AI-901 | Must |
| MVP-006 | Diagnóstico inicial do aluno | Must |
| MVP-007 | Planejamento personalizado | Must |
| MVP-008 | Execução de sessões de ensino | Must |
| MVP-009 | Avaliação independente | Must |
| MVP-010 | Feedback e adaptação pedagógica | Must |
| MVP-011 | Persistência e recuperação de memória | Must |
| MVP-012 | Comunicação e delegação entre agentes | Must |
| MVP-013 | Revisões espaçadas | Must |
| MVP-014 | Interações proativas por evento | Must |
| MVP-015 | Experimentação de métodos pedagógicos | Must |
| MVP-016 | Monitoramento de atualizações nas fontes | Should |
| MVP-017 | Monitoramento detalhado dos custos | Should |
| MVP-018 | Relatórios consolidados de progresso | Should |
| MVP-019 | Integração com calendário pessoal | Could |
| MVP-020 | Comunicação por voz | Could |
| MVP-021 | Dashboard visual automatizado | Could |
| MVP-022 | Interface web própria | Won't |
| MVP-023 | Múltiplas certificações simultâneas | Won't |
| MVP-024 | Algoritmos avançados de otimização pedagógica | Won't |

Must: 15; Should: 3; Could: 3; Won't: 3. Implementação incremental; não se exige o MVP completo na primeira execução. Won't refere-se ao MVP, não exclusão permanente. A proteção contra exceder orçamento permanece obrigatória, mesmo que o monitoramento detalhado seja Should.

## WF-A — Knowledge Pipeline
1. A00 registra objetivo aprovado (ou coordenação humana inicial).
2. A01 descobre fontes, extrai e cataloga conhecimento bruto explicitamente não validado. Prioriza o guia oficial, Microsoft Learn e documentação oficial, com complementos legítimos. Regista origem, versão, data, evidência, duplicidades, conflitos aparentes e incerteza e solicita revisão a A02.
3. A02 verifica fidelidade à evidência original e avalia separadamente correção técnica, vigência, alinhamento aos objetivos oficiais, pré-requisitos e lacunas. Regista a decisão para a revisão exata e solicita correção ou recolha adicional quando necessário. [ADR-012](adr/ADR-012.md)
4. A02 publica base validada e mapa curricular rastreáveis. Não publicar material contraditório não resolvido.
5. Atualizações relevantes acionam revisão, versionamento e análise de impacto no currículo (monitoramento autônomo de fontes é Should).

Fontes iniciais a verificar na execução: guia oficial em https://learn.microsoft.com/en-us/credentials/certifications/resources/study-guides/ai-901/ ; página do exame em https://learn.microsoft.com/en-us/credentials/certifications/exams/ai-901 ; documentação Microsoft Foundry, avaliações práticas oficiais e repositórios oficiais. URLs e objetivos vigentes serão confirmados na F03, não constituem validação nesta baseline.

## Memória e ciclo de vida
| Domínio | Escopo | Informação |
|---|---|---|
| Knowledge Memory | Por certificação | Fontes, raw, conhecimento validado, currículo, banco de questões |
| Learner Memory | Global | Perfil, conhecimento prévio, dificuldades, hipóteses e métodos eficazes |
| Learning History | Por certificação, consolidação global | Sessões, avaliações, experimentos, retenção |
| Operational Memory | Global e contextual | Objetivos, tarefas, decisões, estado, revisões pendentes |

Ciclo de conhecimento: `Discovered → Raw → Under Review → Validated → Published → Outdated/Superseded`. Estados alternativos: `Rejected`, `Disputed`. Somente publicação validada é elegível para ensino formal; preservar versões relevantes, inclusive o histórico de substituição. Artefatos têm proprietário lógico (AGENTS.md). Leituras conforme necessidade e permissão; alterações solicitadas ao proprietário. Restringir acesso a respostas de avaliações. Rastrear fonte, versão, data, decisão, justificativa e evidências relevantes. Distinguir fato, observação, hipótese e conclusão; hipóteses incluem evidências e confiança qualitativa.

## WF-B — Aprendizagem adaptativa
1. Assessor avalia baseline; Analyst interpreta conhecimento prévio, dificuldades e preferências.
2. Strategist combina currículo e perfil; escolhe método, sequência, experimentos e revisões.
3. Tutor executa a sessão e registra atividades, dúvidas, tempo, observações e feedback; adapta explicações sem alterar objetivos ou resultados formais.
4. Assessor avalia com itens inéditos, sem ensinar durante avaliação formal; registra evidências e lacunas.
5. Analyst interpreta eficácia e atualiza perfil; Strategist ajusta o plano.
6. Orchestrator programa revisões e interações quando relevantes. Avaliações posteriores alimentam novo ciclo; outras competências podem avançar durante o intervalo, respeitando pré-requisitos.

Objetivo combinado: exame, conhecimento duradouro e aplicação profissional. Ensino em português, terminologia técnica e simulados em inglês. Avaliação mista e feedback exigente: solicitar fundamentação quando necessário e distinguir compreensão de acerto por adivinhação. Feedback não substitui evidência objetiva.

## Competências
Estados conceituais (não é uma máquina de estados técnica fechada):
- `NotAssessed`: não avaliado; `IdentifiedGap`: lacuna detectada; `Learning`: em aprendizagem.
- `Understood`: compreensão inicial; `Applied`: aplicação demonstrada; `Mastered`: domínio consistente; `Retained`: domínio demonstrado após intervalo; `ReviewRequired`: reforço necessário.

A competência pode regredir, inclusive após domínio ou retenção. A progressão adaptativa considera domínio, pré-requisitos e revisões pendentes; não exige domínio de todos os assuntos antes de estudar qualquer outro.

Dimensões de avaliação: D01 Recall (recuperação sem consulta); D02 Understanding (explicar com palavras próprias); D03 Application (resolver cenários); D04 Reasoning (justificar e comparar); D05 Retention (recuperar e aplicar depois de intervalo).

| Pontuação inicial | Classificação | Ação |
|---|---|---|
| 0–39% | Insuficiente | Reconstruir fundamentos |
| 40–59% | Básico | Reforçar conteúdo |
| 60–79% | Intermediário | Trabalhar lacunas |
| 80–89% | Proficiente | Avançar quando adequado e programar revisão |
| 90–100% | Avançado | Ampliar intervalos quando adequado |

Domínio requer evidências de compreensão e aplicação, não somente nota. Retenção exige avaliação posterior satisfatória. Limites são parâmetros internos iniciais, não notas oficiais do exame.

## Experimentos pedagógicos
Explorar continuamente métodos e aproveitar os que mostram melhores resultados. Candidatos: ensino expositivo, socrático, Active Recall, Spaced Repetition, Feynman, Problem-Based Learning, Learning by Doing, Dual Coding e Interleaving. Não classificar o aluno por supostos estilos fixos de aprendizagem.

Cada experimento registra hipótese, método, baseline, tópico, dificuldade, tempo, avaliação imediata e posterior, feedback, conclusão e confiança. Comparar conteúdos de dificuldade e baseline semelhantes e tempos comparáveis; usar questões inéditas. Registrar revisões/intervenções intermediárias para interpretar retenção. Repetir experimentos antes de conclusões fortes; preferências são evidência complementar. Perfil global reutilizável e revisável.

## Revisões
Intervalos iniciais ilustrativos aprovados como estratégia adaptável: D0 estudo, D1 e D3 revisão, D7 e D14 retenção, D30 verificação de domínio. Desempenho alto pode ampliar intervalos; intermediário mantém frequência e reforça lacunas; insuficiente reduz intervalos e pode mudar método. Datas concretas dependem do progresso e disponibilidade; notificações somente por eventos relevantes. Medir retenção antes de dar feedback/reensinar no teste.

## Preparação para exame
Combinar cobertura curricular, domínio por competência, retenção, aplicação e consistência em simulados inéditos. Não esconder lacunas críticas por média global. Critérios internos em ACCEPTANCE.md; não prometer aprovação.

## Interações e falhas
A00 é contato principal; utilizador pode acessar agentes diretamente. Agentes emitem eventos relevantes e colaboram dentro de permissões. Falhas, ambiguidades, loops e limite de custo devem ser sinalizados e tratados de modo controlado, sem fabricar resultados. Ver CONSTITUTION.md e AGENTS.md.
