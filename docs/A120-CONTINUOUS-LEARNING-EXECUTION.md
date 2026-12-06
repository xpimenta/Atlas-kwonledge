# Action 120 — Tutoria e avaliação contínuas

Baseline `b28a645caeeb26dee0db9ad8d269bf1c27f0aa51`.

## Evidência reportada da Action 119

O operador reportou transferência nativa A03→A04 de 48 documentos em cinco
lotes e uma tarefa nativa de planeamento. A publicação inicial foi rejeitada
com `E_PLAN_EMPTY_SUPPORT`. Sob autorização do operador, dois ponteiros inválidos
foram reconciliados manualmente, com as respostas original e corrigida preservadas
em separado. O plano adaptativo 0.3.0 foi publicado e recuperado em processo novo.
A decisão foi `defer`, a intervenção foi `null` e a hipótese experimental continua
inconclusiva. Esta é evidência reportada, sem reexecução ou validação independente
da operação. A reconciliação manual limita o que se pode concluir sobre a
publicação autónoma e a qualidade semântica do turno inicial. A Action 120 não
altera os artefactos desse ensaio nem usa o plano para executar uma intervenção.

## Base pedagógica

A síntese de Nickow, Oreopoulos e Quan encontrou benefícios da tutoria escolar
individual ou em grupo pequeno, com variação entre implementações. A05 usa
interação individual e ajusta a explicação após observar a tentativa. Esses
resultados em tutoria humana não estimam o efeito deste tutor nativo.
[Nickow, Oreopoulos e Quan, 2024](https://doi.org/10.3102/00028312231208687)

A prática de recuperação melhorou a retenção atrasada nos materiais estudados
por Roediger e Karpicke. A05 solicita uma tentativa antes de apresentar a
resposta, quando o plano e a cobertura permitem. A avaliação imediata da sessão
é formativa e a retenção fica por medir. [Roediger e Karpicke, 2006](https://doi.org/10.1111/j.1467-9280.2006.01693.x)

A orientação da EEF combina ensino inicial explícito, diagnóstico formativo e
feedback orientado a uma ação que o aprendiz pode realizar. O tutor demonstra
um exemplo quando necessário, observa a tentativa real e dá feedback sobre a
tarefa. A06 preserva independência, instrumento próprio e rubrica congelada.
[EEF, Teacher Feedback to Improve Pupil Learning](https://educationendowmentfoundation.org.uk/education-evidence/guidance-reports/feedback)

## Contratos e execução

O recibo A04 identifica destinatário, workspace, publicação, predecessor e
documentos autorizados com SHA-256. A04 recupera a publicação antes de emitir
o recibo. A05 e A06 verificam a cópia local e o contexto de entrega autenticado
pelo operador ou pelo runtime. A06 também verifica a linhagem A02 com os
originais autorizados separadamente. A05 publica sessão e relatório 0.2.0 com
referência ao plano, exposição observada e trabalho em falta. A06 mantém os
contratos 0.5.0 e membership 0.1.0, publica evidência na própria custódia e usa
o recibo existente para A03. Os guias descrevem reconciliação, pacotes,
autorizações e recuperação.
[Guia A05](../agents/a05-personalized-tutor/skills/tutor-session/CONTINUOUS-EXECUTION.md) ·
[Guia A06](../agents/a06-independent-assessor/skills/diagnose-competency/CONTINUOUS-EXECUTION.md)

Dependem do runtime autorizado a autenticação dos eventos, os tempos medidos,
a entrega, o isolamento efetivo e a qualidade pedagógica. O limite temporal é
verificado nos checkpoints fornecidos pelo operador. A espera não dispara
timeout automático. Os testes usam apenas fixtures e submetem a resposta como
entrada de um participante externo simulado. Nenhuma execução nativa,
implantação ou critério de aceitação foi fechado.

## Verificação offline

A suíte completa passou com 344 testes distintos, incluindo 23 de tutoria.
A validação dos 32 schemas, `pip check` e `git diff --check` também passaram.

A regressão de integração usa o mesmo plano autorizado para A05 e A06, com
workspaces separados. A05 publica o relatório e A06 recebe-o após a correção
cega como evidência procedimental reportada. A06 emite a publicação custodial.
A03 conserva a hipótese inconclusiva e a referência ao perfil anterior.
A04 publica a adaptação seguinte com referência ao plano anterior. Os testes
também exercitam defer, intervenção nula, espera, interrupção, retoma, processo
novo, revogação, digests alterados e freeze antes da resposta.

## Integração A00 ainda necessária para o MVP WhatsApp

- Resolver o vínculo autorizado entre remetente, aprendiz e objetivo e o destino
  atual de cada mensagem. Parar perante identidade desconhecida, ambígua ou
  revogada.
- Reconciliar a custódia e os checkpoints exatos, deduplicar eventos e envios,
  retomar sessões após respostas reais ou falhas e impedir efeitos cruzados
  entre objetivos ou sessões simultâneas.
- Obter a autorização em vigor para tutoria, avaliação e notificações, cada
  uma no seu escopo. Honrar defer/null, e encaminhar interrupções, falhas ou
  ausência de autorização sem gerar respostas ou reiniciar tarefas semânticas.
- Encaminhar somente projeções autorizadas no canal, incluindo perguntas A06
  após freeze e respostas para a atribuição correta. Manter gabaritos em A06 e
  referências de custódia e histórico ao encaminhar A06→A03→A04.
