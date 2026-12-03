# Action 092 — A05 Personalized Tutor

Baseline: 929227de5292d4809f227453f53df010319207d9.

Implementado em código-fonte: identidade A05 e skill tutor-session 0.1.0,
contratos independentes JSON Schema de sessão/relatório, consumo exato do descriptor
LearningPlanUpdated 0.1.0 e handoff LearningSessionCompleted para A03/A06.
A verificação reutiliza a recuperação A04, cadeia A03/A02, referências curriculares,
conhecimento autorizado, titularidade e grants atuais antes de cada operação.
Exige autorização explícita de execução e orçamento; não altera estratégia A04.

A conversa nativa produz explicações, exemplos, pedidos de participação, respostas
reais, feedback e adaptações. O helper apenas valida e persiste checkpoints numerados
imutáveis com prefixo verificável. Relatórios terminais preservam as atividades feitas,
respostas, observações com bases e distinção observado/inferência, feedback, adaptações,
lacunas, atividades incompletas e observações experimentais sem declarar eficácia.
Conclusão explícita exige atividades concluídas; interrupção conserva trabalho parcial.
Durações planeadas são separadas de segundos cumulativos medidos e da sua origem.
Tempo desconhecido permite apenas interrupção; esgotado impede novos turnos de ensino;
excesso observado pode ser registado numa interrupção, sem ocultar o desvio.

Evidência runtime reportada: o brief do utilizador em 2026-12-03 informa que a Action
091 concluiu o primeiro plano A04 nativo, sintético e autorizado, para 15 minutos,
com exemplos resolvidos, explicações guiadas e seleção de categorias. A hipótese é
provisória e o sucesso prospetivo requer >=75% dos critérios aplicáveis numa avaliação
independente posterior. Nenhuma sessão foi executada. Ambiente reportado: Atlas Lab;
versão/provider e logs não fornecidos. Sem verificação independente nem acesso a
artefactos. [Registo de capacidade](PLATFORM-CAPABILITIES.md#action-091--plano-a04-reportado-na-action-092).

Limites: o chamador autentica autorização, respostas e medição; IDs não são assinaturas.
Schemas/guards não provam fidelidade semântica, pertinência pedagógica, veracidade de
observações, aderência das explicações ao método ou confidencialidade dos gabaritos.
O orçamento requer medição antes/depois de cada turno nativo limitado; não existe
preempção automática da conversa. Checkpoints são duráveis; uma fala entregue antes
da persistência pode ter entrega ambígua e exige reconciliação, sem promessa exactly-once.
A recuperação integral do prefixo é adequada ao ensaio mínimo, sem otimização de histórico.
Sem atualização longitudinal A03, adaptação A04, avaliação independente ou automação.

Sem novas dependências, acesso a Atlas Lab, execução nativa, deployment, commit, push
ou despesa. Todos os AC permanecem OPEN, incluindo AC-009 e AC-010.
Próximo passo mínimo: autorizar separadamente o ensaio nativo A05 com o descriptor
real Action 091, autorização explícita de execução e medição do orçamento de 15 minutos,
seguindo o [guia preparado](../agents/a05-personalized-tutor/skills/tutor-session/EXECUTION.md).

Validação offline em 2026-12-03, ambiente `.venv` existente: suite completa por
subdiretório, `.venv/bin/python -B -m unittest discover -s tests/<suite> -p 'test_*.py' -q`.
**252 testes aprovados**: assessment 31, contracts 47, curriculum 11, extraction 82,
identity 10, learner_profile 13, learning_plan 29, review 10, tutoring 19.
As 19 regressões A05 cobrem autorização explícita e plano exato, titularidade,
revogação/escopo, contratos, progressão, evidência, duração, interrupção, recuperação,
corrupção, confirmação de escrita perdida, colisão imutável, relatório e handoff.
`git diff --check` sem erros. Evidência exclusivamente offline e sintética.
