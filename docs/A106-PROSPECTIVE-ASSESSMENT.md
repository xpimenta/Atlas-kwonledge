# Action 106 — Prospective Assessment Integration

Baseline: `627145d2e0e7f4efc85c28b131cf94e3558febcc`.
Implementação em código-fonte, offline e sintética. Todos os critérios de aceitação
permanecem abertos. Sem execução nativa, deployment, commit, push, dados reais ou
acesso a artefactos Atlas Lab.

## Implementação

Assessment 0.4.0 reutiliza o contrato diagnóstico 0.3.0 e o verificador de plano
adaptativo A04 0.2.0. Uma autorização de avaliação própria vincula o plano exato;
`defer` continua sem autorizar avaliação ou intervenção. Antes de geração e seleção,
o plano e a cadeia transitiva são recuperados sem nova semântica. Os perfis de
assessment 0.1.0–0.3.0 mantêm o comportamento histórico.

O contrato independente membership 0.1.0 vincula assignment, assessment, learner,
goal, objective, construct, rubric e plano por referências exatas. A06 determina
semanticamente a inclusão/exclusão de todos os critérios. Verificações determinísticas
rejeitam cobertura parcial de decisões, duplicados, seleção vazia, objetivo errado,
atestação ambígua ou de construto inválido e alterações de artefactos. A publicação
fixa os pares únicos item_id/criterion_id e o denominador antes de respostas.

A submissão 0.4.0 exige membership verificado, inclusive para respostas vazias.
Qualquer artefacto de resposta preexistente impede o primeiro congelamento.
A correção recebe apenas a rubrica congelada e respostas atuais; o pacote não
inclui plano, hipóteses, seleção, limiar, resultado esperado ou notas anteriores.
O receipt mínimo referencia membership/assessment/rubric/plano e denominador para
um futuro consumidor A03 autorizado. Não há implementação de avaliação do experimento.

A métrica original é preservada: respostas ausentes contam como não satisfeitas no
denominador fixo; notas ausentes/inválidas tornam a avaliação do experimento
indisponível. Mantêm-se condições de inevaluabilidade por congelamento ausente/tardio,
ambiguidade, denominador vazio, alteração de assessment/criteria ou desalinhamento
objective/construct. O experimento histórico continua inevaluável e sem correção
retrospetiva. A05 adaptativo e nova adaptação longitudinal A03 não são implementados.

[Contrato e limites](../contracts/assessment/PROSPECTIVE.md) ·
[Guia nativo limitado](../agents/a06-independent-assessor/skills/diagnose-competency/PROSPECTIVE-EXECUTION.md).

## Evidência e política

A Action 105 fica registada como relato do utilizador, recebido em 2026-12-06,
sem auditoria independente. Inclui dois handoffs A00/A06 → A03 → A04, recuperação
histórica sem semântica, falha A04 por dependências transitivas e resolução por
acesso autorizado à raiz original. Revision 8 recuperada num processo novo;
reconciliação manual necessária. SHA-256 final reportado:
`a24f46c4f50c40040577deb9c518bfd1623d0137590d18fbe3dd29862460540f`.
Versão/provider e data efetiva de execução não fornecidos.
[Registo de capacidades](PLATFORM-CAPABILITIES.md).

O guia A00 exige agora disponibilidade da raiz autorizada e de toda a cadeia
transitiva no workspace real antes de dispatch. Não se cria transporte de artefactos
nem serviço de armazenamento. A skill de engenharia recebeu atualização ligada do
registo, experimento, limitações, workflows e changelog com conhecimento reutilizável
sanitizado; os detalhes específicos permanecem neste repositório.

A política permanente permite uso normal das contas de subscrição registadas sem
telemetria independente de faturação nem confirmações financeiras repetidas.
Compras, créditos API pagos e serviços faturados separadamente exigem autorização.
Guias ativos A00/A04/A06 e operações LLM foram alinhados; evidência histórica preservada.

## Limitações e menor próximo passo

Digests verificam integridade, não autoria. O chamador autentica autorizações e
serializa operações por assignment; armazenamento continua fronteira de confiança.
Alinhamento semântico e ausência de contaminação no runtime exigem validação nativa;
um booleano atestado e um pacote isolado não provam qualidade ou confidencialidade.
Recuperação após escrita durável não repete seleção; falha antes da publicação exige
reconciliação manual. Não há garantia exactly-once nem novo mecanismo de transporte,
coordenação ou experimentação genérica.

Menor passo seguinte: rever autorização própria, descritores e preflight para um
único ensaio nativo sintético de congelamento → submissão → correção isolada →
recuperação, seguindo o guia preparado. Esta Action não autoriza nem executa o ensaio.

## Verificação offline

Usada a `.venv` existente, sem instalação de dependências. Executada a suite
histórica completa por diretório com `.venv/bin/python -B -m unittest discover
-s tests/<suite> -p 'test_*.py' -q`: 294 testes históricos aprovados, distribuídos
por assessment 31, contracts 47, curriculum 11, extraction 82, identity 10,
learner_profile 31, learning_plan 43, review 10, tutoring 19 e orchestration 10.
A passagem completa incluiu ainda as primeiras seis regressões prospectivas
(300 aprovações nessa passagem). A passagem final das oito regressões prospectivas passou (200,843 s):
**302 testes distintos aprovados no total**, 294 históricos e 8 novos.
Os JSON Schemas de assessment foram verificados
com Draft202012Validator.check_schema; `git diff --check` passou.

As regressões cobrem autorização distinta mesmo com defer, submissão sem membership,
classificação ambígua/construto inválido, decisões duplicadas/incompletas/vazias,
objetivo divergente, referências/denominador/métrica alterados, respostas vazias,
congelamento retrospetivo, revogação, perda de confirmação, recuperação sem callback
e ausência de plano/métrica no pacote de correção. A recuperação por CLI num novo
interpretador e a alteração de texto válido da rubrica foram verificadas também
separadamente após refinamento dos testes.
