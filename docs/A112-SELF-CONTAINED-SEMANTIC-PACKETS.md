# Action 112 — Pacotes semânticos autocontidos

Baseline: 06d303b5716e6b543215dd72ea94a127bfc412a3. Trabalho offline, sem execução
nativa, deployment, nova versão de contrato ou alteração pedagógica.

## Investigação e decisão

A leitura dos contratos assessment 0.5.0 e prospective-membership 0.1.0, do resolvedor
`diagnostic.REGISTRY` e dos três produtores de dados confirmou que os comandos
entregavam dados, mas deixavam as instruções e schemas ao operador. Os validadores
existentes já resolvem referências entre versões. Reutiliza-se esse mecanismo para
projetar apenas a definição de saída e referências alcançáveis, sem copiar definições
manualmente, empacotar contratos inteiros ou criar infraestrutura de dispatch.

Geração recebe instruções, prepare autorizado e schema keyset completo. Seleção
recebe instruções, rubric/rules e schema do array decisions (não membership completo).
Graduação recebe instruções, keyset congelado, respostas atuais, digests e schema
grading, incluindo judgment de 0.1.0. O preflight compara instruções e schema com
as fontes atuais e exige os campos exatos de dados antes de emitir o pacote.
Schemas não acrescentam histórico, notas anteriores, hipóteses, limiares ou resultados
experimentais esperados. Texto livre continua a exigir disciplina e revisão semântica;
a validação estrutural não demonstra confidencialidade ou resistência a injeção.

## Evidência parcial reportada — Action 111

Fonte: relato do operador nesta Action 112, não verificado independentemente no
runtime. A Action 111 consumiu uma geração semântica, cujo contexto recebeu instruções
que exigiam keyset mas não o schema completo. Parou sem assessment, membership,
respostas ou resultados. Não constitui execução bem-sucedida nem evidência de qualidade
semântica. Não houve nova execução nativa nesta ação.

## Revisão das outras etapas e compatibilidade

Seleção tinha uma lista textual de campos, mas nenhum schema completo do array.
Graduação remetia para grading 0.5.0 e dependia de judgment 0.1.0 sem o disponibilizar
no contexto. Ambas são abrangidas pelo novo envelope. Os guias históricos 0.1.0–0.4.0
também dependem de montagem manual do contexto; permanecem inalterados por
compatibilidade e não recebem uma alegação de completude automática. Os callbacks
Python continuam interfaces de dados; o chamador deve usar packet/check se fizer
um dispatch próprio. Não foi implementado outro estágio ou agente.

## Limitações

A completude determinística não garante adequação pedagógica ou comportamento do
modelo. Independência efetiva e confidencialidade de runtime continuam por verificar.
Todos os critérios de aceitação abertos permanecem abertos. Sem retries semânticos,
infraestrutura nova ou alterações à política permanente de subscrição.

## Verificação offline

Usada a `.venv` existente, sem dependências novas. A regressão final de assessment
passou: 45 testes em 395,044 s. O teste integrado final dos pacotes passou também
isoladamente em 82,739 s: três envelopes reais da CLI, saídas sintéticas contra os
schemas projetados e consumidores exatos existentes, recuperação sem semântica,
rejeição de instruções/schema/dados incompletos, evidência adicional e digests
alterados. Inclui a definição judgment entre versões e ausência de referências
externas pendentes. Não mede qualidade semântica nativa.

Os 26 schemas de contratos passaram `Draft202012Validator.check_schema`.
Schemas assessment/membership e contratos de planos permanecem iguais ao baseline.
`git diff --check` passou.

A suite offline completa por diretório passou. Contagem final: **308 testes
 distintos**, distribuídos por assessment 45, contracts 47, curriculum 11,
extraction 82, identity 10, learner_profile 31, learning_plan 43, orchestration 10,
review 10 e tutoring 19. A primeira descoberta de assessment executou ainda dez
repetições herdadas do fixture; a execução final de 45 usa apenas o novo teste de
pacotes e as 44 regressões anteriores. Todos os resultados foram aprovados.
