# Action 097 — análise longitudinal A03

Baseline: `9b6df5f0c9354be926b96d637f5e5b63ee0190fa`.
Implementação local em 2026-12-05; sem execução nativa, deployment, commit, push,
novas dependências, despesa ou acesso a artefactos Atlas Lab.

O contrato independente learner-profile 0.2.0 e `longitudinal.complete` acrescentam
uma transição limitada de perfil 0.1.0 para 0.2.0. Reutilizam validação A03/A06,
recuperação A04/A05, autorização de identidade/reutilização pública e publicação
imutável. O helper verifica escopo, proveniência, referências/digests, titularidade,
objetivo e cronologia explicitamente atestada. Um único turno semântico interpreta
as evidências, atualiza cada hipótese anterior e publica um perfil ligado ao
predecessor exato. Recuperar publicação existente não repete análise.

Diferenças numéricas são determinísticas e não alteram notas. Comparabilidade
semântica é um juízo separado. O experimento fica explicitamente `unevaluable`,
com `success: null`, porque o contrato original não define inequivocamente os
critérios aplicáveis. A nota global nunca substitui esse critério. A04 recebe um
handoff 0.2.0 para decisão futura; o percurso inicial 0.1.0 continua compatível.
Não há seleção de estratégia nem implementação de adaptação A04.

## Evidência runtime reportada

Fonte: brief do utilizador recebido em 2026-12-05. Ambiente nativo reportado no
histórico do projeto; versão/provider/datas exatas das execuções não fornecidos.
Nenhum artefacto ou log foi inspecionado independentemente. Esta tabela conserva
relatos, não cria resultados nem conteúdo de artefactos.

| Action | Observação reportada | Limite |
| --- | --- | --- |
| 085 | Avaliação sintética inicial: 3/6, 50% | Diagnóstico inicial, sem prova de aprendizagem real |
| 088 | Perfil inicial A03 | Hipóteses provisórias |
| 091 | Plano provisório A04 | Métrica original ambígua quanto à pertença dos critérios aplicáveis |
| 094 | Incluída no intervalo solicitado para registo | O brief não fornece atividade, resultado ou artefacto; permanece desconhecido |
| 095 | Sessão interrompida; duas de quatro atividades concluídas | Intervenção incompleta; não converter em sessão concluída |
| 096 | Paragem antes da geração de avaliação por preocupações de novidade | Sem nova avaliação ou nota atribuível a esta ação |
| 096.A | Avaliação sintética posterior: 6/6, 100% | Comparabilidade e independência dos critérios limitadas |

Foi também reportado acesso inadvertido a respostas anteriores **depois** da geração
e congelamento dos itens. A classificação isolada terá recebido apenas a rubrica
congelada e as respostas atuais. São limitações procedimentais reportadas e não
verificadas, a autorizar num registo separado; não se presume que constem dos
artefactos A06. Não existe acesso a gabaritos neste incremento A03.

A diferença reportada é +3 pontos em seis e +50 pontos percentuais. Não estabelece
equivalência, melhoria causal, aprendizagem real, domínio, retenção ou eficácia do
método. A contagem igual de critérios não resolve diferenças de dificuldade,
conteúdo, construto ou independência. O experimento original permanece inevaluável;
não se redefine retrospetivamente. Não há nova conclusão sobre capacidades gerais
da plataforma que justifique promover estes relatos a evidência reutilizável da skill.

## Verificação e limites

As regressões são exclusivamente sintéticas: autorização/revogação, integridade,
cronologia, vínculos e escopo inconsistentes, notas preservadas, exposição 2/4 com
interrupção, experimento inevaluável apesar de 6/6, atualização de hipóteses,
recuperação após confirmação perdida, corrupção, ausência de acesso a gabaritos e
falha sem retry semântico. Os resultados da suite completa constam abaixo.

Digests não autenticam autoria. O chamador autentica descritores, principal,
autorizações e atestações de cronologia/procedimento. Resolução de referências
não prova suporte semântico. Não há confidencialidade ou qualidade pedagógica
empiricamente demonstrada. Falha antes da publicação durável exige reconciliação
manual; não há garantia de execução semântica exatamente uma vez. O contrato não
implementa atualizações repetidas 0.2.0→0.2.0.

Todos os critérios anteriormente abertos permanecem abertos, incluindo AC-005 e
AC-006. O menor passo seguinte é preparar, num ensaio separadamente autorizado,
os descritores exatos e as atestações de cronologia e limitações; depois seguir o
[guia nativo](../agents/a03-learning-analyst/skills/analyze-learner/LONGITUDINAL.md).
Esta ação não autoriza nem executa esse ensaio.

Validação final em 2026-12-05, usando a `.venv` existente, sem instalações:
`.venv/bin/python -B -m unittest discover -s tests/<suite> -p 'test_*.py' -q`
por cada uma das nove suites. **270 testes aprovados**: assessment 31, contracts 47,
curriculum 11, extraction 82, identity 10, learner_profile 31 (13 históricos e 18
longitudinais), learning_plan 29, review 10, tutoring 19. `git diff --check` sem
erros. Esta evidência é apenas offline e sintética; não fecha qualquer AC.
