# Action 114 — análise prospectiva A03

Baseline: `5e8390f8002115229156a0d912d245eee013a5d4`. Implementação offline,
sem execução/deployment nativo, serviços adicionais ou novas dependências.

## Investigação antes da implementação

Consultados em 2026-12-06:

- Black e Wiliam (2009), [Developing the theory of formative assessment](https://www.bates.edu/research/files/2018/07/Black-Wiliam2009_Article_DevelopingTheTheoryOfFormative.pdf):
  evidência é recolhida, interpretada e usada para fundamentar decisões instrucionais.
  Uma classificação isolada não demonstra melhoria nem valida uma intervenção.
- Institute of Education Sciences, [WWC Procedures and Standards Handbook 2.1,
  padrões piloto de caso único](https://ies.ed.gov/ncee/wwc/Docs/referenceresources/wwc_procedures_v2_1_standards_handbook.pdf):
  medição repetida, fases e manipulação sistemática distinguem avaliação experimental
  de uma simples observação antes/depois. É uma referência histórica de princípios,
  não uma alegação de conformidade com os padrões WWC atuais.
- IES, [Understanding WWC Intervention Reports That Summarize Single-Case Design
  Research](https://ies.ed.gov/ncee/wwc/Document/273): analisar primeiro o desenho
  experimental antes de atribuir força à evidência causal.

Decisão: reutilizar as fronteiras determinísticas existentes A06/A04 e a publicação
imutável. Um incremento opt-in A03 0.3.0 é menor, reversível e mantém a autoridade
pedagógica nos agentes nativos. Um framework experimental, novas bases de dados ou
um segundo avaliador não resolveriam a falta de evidência procedimental e acrescentariam
custo e manutenção. Nenhuma nova capacidade de plataforma foi presumida ou ensaiada.

## Contrato e garantias

`contracts/learner_profile/prospective.py` prolonga o percurso longitudinal por um
perfil prospectivo, preservando integralmente os percursos 0.1.0/0.2.0. O plano
adaptativo já verificado determina o predecessor longitudinal exato. Aceita A06
0.4.0/0.5.0 e membership 0.1.0. Verifica autorizações atuais, proprietário/objetivo,
digests, cadeia A02/A03/A04, assessment, respostas, notas e evidência de competência.
A recuperação A06 existente verifica internamente critérios/gabarito e recalcula a
integridade das notas, sem nova correção semântica. As duas saídas A06 devem existir
antes da recuperação; o A03 não reconstitui uma avaliação ausente.

Só pares item/critério congelados entram no numerador e denominador. Resposta ausente
vale zero no denominador fixo; o total geral da avaliação não substitui a métrica.
A comparação usa frações exatas e o limiar decimal original; `value` é uma
representação numérica de apresentação, sem arredondamento na decisão do limiar.

O contrato distingue resultado observado, métrica, avaliabilidade procedimental,
evidência a favor/contra a hipótese e limites causais. Procedimento ausente, reportado,
incerto, violado ou sem referências produz `unevaluable` e disposição `inconclusive`.
Todos os checks com atestação `verified` e referências íntegras permitem apenas
`procedurally-evaluable`: não provam a verdade das atestações, independência nem
validade científica. `validity`, `causal_effect` e `learning_effectiveness` permanecem
`not-established`. Os juízos textuais e a suficiência semântica exigem revisão humana.

O pacote da única chamada semântica contém instruções, contexto exato, referências
públicas transitivas resolvidas e schema autoritativo inline sem `$ref`. Referências
de custódia aos gabaritos permanecem opacas; os respetivos conteúdos não são entregues
a A03. Cada citação resolve num JSON pointer do contexto nomeado. A publicação
reverifica o contexto e é recuperável sem callback. Falhas não provocam retry automático.
A recuperação idempotente reutiliza a persistência existente; não há infraestrutura nova.

## Action 113 e aceitação

Preservar como evidência runtime **parcial reportada**: assessment 0.5.0, membership
0.1.0, um critério aplicável congelado, resultado observado 1/1, publicação nativa e
recuperação em processo novo reportadas. A resposta sintética veio de tarefa nativa
delegada. Contexto independente do aprendiz e expectativas de correção anteriores à
submissão não foram demonstrados. A validade experimental continua aberta. Os testes
reproduzem essa distinção, sem converter uma fixture numa verificação do runtime.

Todos os critérios de aceitação anteriormente abertos permanecem abertos. Não foram
alterados perfis históricos, experiências originais, membership ou notas. A04/A05
não foram expandidos; A04 histórico não aceita o novo handoff. Não houve deployment,
execução nativa, despesa adicional nem encerramento de critérios pedagógicos.

## Procedimento e validação

[Procedimento nativo preparado](../agents/a03-learning-analyst/skills/analyze-learner/PROSPECTIVE.md).
A política permanente de subscrição mantém-se; não introduz novo gate financeiro.
Os testes offline usam a `.venv` existente e callbacks sintéticos. A execução final
completa por diretório passou com **325 testes distintos**, incluindo 17 novos:
assessment 45, contracts 47, curriculum 11, extraction 82, identity 10,
learner_profile 48, learning_plan 43, orchestration 10, review 10 e tutoring 19.
Comando: `.venv/bin/python -B -m unittest discover -s tests/<suite> -p 'test_*.py' -q`.
Os 27 schemas passaram `Draft202012Validator.check_schema`; `git diff --check`
passou. Não foram instaladas dependências. As duas verificações preliminares de
learner_profile também passaram (44 testes cada), sem substituir a execução final.

As regressões cobrem 1/1 com procedimento ausente/reportado e validade não
estabelecida; respostas ausentes no denominador; exclusão de critérios não
aplicáveis; cinco operadores e comparação exata de 1/3; atestações com/sem
referências; vínculos, revogação, recibo inválido, corrupção, alterações durante
a análise, citações inválidas, isolamento do pacote, preservação histórica e
recuperação após perda de acknowledgement sem nova chamada semântica.
