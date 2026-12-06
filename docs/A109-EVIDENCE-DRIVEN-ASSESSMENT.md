# Action 109 — avaliação direcionada pela evidência

Baseline: `5e9edb1328333134a8794f7f8d5d4f537f7adb93`. Trabalho local em
2026-12-06. Sem execução nativa, instalação, deployment, commit ou push.
Todos os critérios de aceitação abertos permanecem abertos, incluindo os de
qualidade semântica, isolamento, recuperação nativa e consumidores adaptativos.

## Investigação antes da implementação

Fontes consultadas em 2026-12-06, antes das alterações de código:

- Mislevy, Almond e Lukas (ETS, 2003), [A Brief Introduction to Evidence-Centered
  Design](https://www.ets.org/research/policy_research_reports/publications/report/2003/hsgs.html):
  organizar a avaliação por argumentos de evidência e articular modelos de
  proficiência, evidência e tarefas. Sustenta explicitar a inferência e desenhar
  tarefas que produzam observações relevantes; não fornece quotas para este projeto.
- National Research Council (2006), [Systems for State Science Assessment,
  capítulo 5](https://www.nationalacademies.org/read/11312/chapter/7): contexto e
  propósito determinam conhecimentos, condições e evidências adequadas às inferências.
  Aplicação local: dimensionar o instrumento pelo objetivo autorizado e limitar
  interpretações à cobertura observada, sem converter uma tarefa em domínio global.
- Arieli-Attali et al. (2019), [Expanded Evidence-Centered Design](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2019.00853/full):
  explicitar objetivos e processos de aprendizagem e o alinhamento dos modelos de
  proficiência, evidência, tarefa e montagem. Ajuda a distinguir evidência direcionada
  de uma avaliação abrangente; não demonstra validade psicométrica deste incremento.

As fontes sustentam o princípio claim → evidence → task. Não estabelecem os limites
1–6/1–4, a escala binária, o conjunto de dimensões ou os limiares da métrica Atlas.
Esses são limites locais versionados; validade e suficiência continuam juízos de
A06 a verificar empiricamente. Não foram importados IRT, CAT ou inferência bayesiana.

## Alternativas e decisão mínima

| Alternativa | Valor e viabilidade | Custo, risco e reversibilidade |
|---|---|---|
| Manter 0.4.0 e impor três itens/seis critérios | Não resolve a inadequação da restrição fixa | Sem código; mantém a paragem atual mesmo quando outra montagem poderia ser adequada, hipótese ainda não validada |
| Perfil opt-in 0.5.0 no helper existente | Contagens limitadas, propósito explícito, mesmo freeze e verificação de linhagem | Alteração pequena de código; sem novos serviços, chamadas semânticas ou custos externos; rollback por não selecionar o perfil |
| Motor genérico, CAT ou novo isolamento | Excede o problema demonstrado e exige validação adicional | Mais estado, dependências, latência, manutenção e pressupostos de segurança; rejeitado |

Escolhido o perfil 0.5.0. Native First: reutilizadas as operações nativas já previstas
para geração, seleção e correção, mantendo a CLI como fronteira determinística.
O registo de capacidades da skill e as limitações de acesso/contexto foram revistos;
nenhuma capacidade nova de OpenBot/provider foi pressuposta ou declarada validada.
Não há autorização nesta Action para ensaio funcional ou custos adicionais. A política
permanente mantém uso normal das contas de subscrição autorizado sem telemetria de
faturação separada nem confirmações repetidas; compras, créditos API e serviços
cobrados separadamente exigem autorização explícita.

## Implementação e garantias

[Contrato 0.5.0](../contracts/assessment/TARGETED.md): propósito autorizado
`targeted-evidence`, 1–6 itens, 1–4 critérios por item, dimensões escolhidas por A06,
justificação congelada e atestações de suficiência e independência. Contagens são
limites experimentais; não se reduz o instrumento para produzir uma execução feliz.
Ausência de suporte continua a parar antes da publicação de questões.

Pontos possíveis e obtidos derivam exclusivamente da rubrica congelada; faltas
mantêm o denominador e valem zero. Percentagem mantém arredondamento a duas casas.
Retirada a classificação global no novo perfil; históricos mantêm-na. Evidência
permanece parcial, sem domínio ou retenção demonstrados.

Mantidos os checks de autorização, unidade/objetivo, excertos exatos, publicação
imutável, recuperação e membership obrigatória anterior a respostas. O plano A04
0.2.0 e a métrica original são reutilizados literalmente; nenhuma mudança de
threshold, construto, regras, política de respostas ausentes ou consumidores.
A independência semântica e a suficiência não são demonstradas por JSON Schema:
pertencem ao juízo nativo A06. Não há novo verificador ou relaxamento de evidência.

AGENTS/SKILL ficaram operacionais e curtos, com encaminhamento por versão. O guia
histórico foi preservado em HISTORICAL-EXECUTION.md, fora dos novos pacotes semânticos.
Geração, seleção e correção têm pacotes próprios; correção não recebe plano, métrica,
seleção, hipótese, limiar, resultado esperado ou notas anteriores. Contextos frescos
são requisito funcional; não são garantia de confidencialidade imposta pelo runtime.
Mantêm-se confiança no caller/filesystem e serialização por assignment. Sem nova
infraestrutura de armazenamento, isolamento ou recuperação automática.

## Action 108 — evidência runtime parcial

Fonte: relato do operador no pedido da Action 109, registado em 2026-12-06;
ambiente/runtime/provider, data exata, logs e artefactos originais não fornecidos
nem inspecionados nesta implementação. Estado: evidência reportada, parcial,
não reproduzida nem auditada independentemente.

Observação reportada: A06 julgou quatro unidades validadas insuficientes para
exatamente três itens e seis critérios independentes e parou antes da geração.
Isto apoia apenas a ocorrência reportada da paragem semântica naquela execução.
Não prova suficiência das unidades para qualquer instrumento menor, qualidade de
questões, seleção prospectiva, pontuação, recuperação ou confidencialidade. Não há
resultado de avaliação nem experiência de eficácia concluída a substituir. O novo
perfil não converte retroativamente o stop em sucesso e não altera assessment 0.4.0.

## Verificação offline

Usada a `.venv` existente, sem instalar dependências. Executada a suite completa
por diretório com `.venv/bin/python -B -m unittest discover -s tests/<suite>
-p 'test_*.py' -q`: **307 testes distintos aprovados**, sem falhas, em 690,76 s.
Distribuição: assessment 44, contracts 47, curriculum 11, extraction 82, identity 10,
learner_profile 31, learning_plan 43, orchestration 10, review 10 e tutoring 19.
As cinco regressões novas passaram ainda na execução focada final (100,474 s),
incluindo os refinamentos dos limites de 24 pontos e arredondamento.

Cobertura nova: contagens variáveis e limites, subconjunto de dimensões e análise,
IDs duplicados, atestações inválidas, suporte inexato, propósito autorizado, stop
sem keyset, membership anterior a respostas, respostas ausentes, pontuação 1/4,
24/24 e 1/3, grading incompleto, recuperação sem callbacks e rejeição de instrumento
variável pelo schema 0.4.0. O teste integrado compara o plano original por bytes e
a métrica inteira por igualdade exata após publicação e recuperação 0.5.0.

Draft202012Validator.check_schema passou para assessment 0.1.0–0.5.0.
Comparação por bytes contra HEAD confirmou 12 ficheiros históricos inalterados:
schemas históricos/membership, fixtures de assessment e ficheiros versionados de
learning_plan. O guia histórico preservado também coincide por bytes com o original.
`git diff --check` passou. Não houve alteração de artefactos históricos no repositório.

Fixtures semânticas sintéticas verificam contratos e controlo determinístico, não
suficiência pedagógica, independência semântica real ou comportamento de um modelo.
A execução completa e a focada final cobrem os testes finais; os testes adicionais
de limites foram refinados durante a passagem completa e validados na focada final.

## Menor passo seguinte

Preparar/rever uma autorização própria para um único ensaio nativo sintético
0.5.0 com o objetivo e as evidências originais, seguindo o
[guia conciso](../agents/a06-independent-assessor/skills/diagnose-competency/TARGETED-EXECUTION.md).
A06 começa por reavaliar suficiência; se parar, esse é um resultado válido do ensaio.
Sem autorização de execução nesta Action e sem fechar critérios de aceitação.
