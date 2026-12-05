# Action 100 — estratégia adaptativa A04

Baseline: `dd3b651b972fa45cc905023fdc489de297dc1784`.
Implementação local em 2026-12-05; sem execução nativa, deployment, commit, push,
despesa, dependências novas ou acesso a artefactos Atlas Lab.

O contrato independente learning-plan 0.2.0 e `adaptive.complete` acrescentam a
capacidade mínima de manter, ajustar, substituir ou adiar a estratégia. Reutilizam
a verificação longitudinal A03, proveniência A02 e autorização de identidade.
O turno nativo único decide com suporte em referências verificadas; os controlos
determinísticos verificam publicação, escopo, tempo, autorização e recuperação.
Podem publicar uma decisão sem nova intervenção. Não há sessão ou mudança forçada.

A nova experiência é apenas prospetiva: construto/objetivo, inclusão/exclusão,
numerador/denominador fixos, limiar/operador, tratamento de respostas ausentes e
condições de inevaluabilidade são campos obrigatórios. A pertença exata terá de ser
congelada antes das respostas sob autoridade A06. A implementação atual A06 não
suporta esse protocolo. O handoff 0.2.0 bloqueia explicitamente execução por A05
0.1.0/A06 0.3.0; não converte contratos históricos nem expõe o plano à classificação.

## Action 099 — evidência runtime reportada

Fonte: brief do utilizador de 2026-12-05; ambiente nativo reportado, provider e
versões exatas não fornecidos. Não houve inspeção independente de logs/artefactos.
Foi reportada publicação e recuperação do primeiro Learner Profile 0.2.0 após
correção explicitamente autorizada de um ponteiro inválido, sem repetir análise
semântica. Avaliações 3/6 e 6/6; intervenção 2/4 atividades; hipótese inconclusiva;
comparabilidade e eficácia do método não estabelecidas; experiência original
inevaluável por pertença ambígua dos critérios. O incremento preserva esses limites
sem recalcular sucesso com base na nota global ou reparar a métrica retrospetivamente.
Este relato não estabelece uma garantia geral de plataforma e não justifica alterar
o registo reutilizável de capacidades da skill com resultados específicos do projeto.

## Limitações e próximo passo

Digests não autenticam autoria; o chamador autentica descritores e autorização
humana atual. Pointers resolvidos não provam suporte semântico. A qualidade da
estratégia, alinhamento do construto e eficácia não estão empiricamente verificados.
Recuperação após publicação durável não repete planeamento; falha antes da escrita
exige reconciliação manual, sem garantia exactly-once. Apenas a primeira adaptação
0.1.0→0.2.0 é suportada. Não há execução de congelamento, avaliação ou comparação
futura. Todos os critérios abertos, incluindo AC-007 e AC-008, permanecem abertos.

Menor passo seguinte: rever os descritores exatos e a autorização limitada de um
ensaio nativo separado, seguindo o [guia](../agents/a04-learning-strategist/skills/adapt-learning/EXECUTION.md).
Esta ação não autoriza nem executa esse ensaio.

## Verificação offline

Em 2026-12-05, usando a `.venv` existente e sem instalações, executada toda a
suite com `.venv/bin/python -B -m unittest discover -s tests/<suite> -p 'test_*.py' -q`
por cada diretório: assessment 31, contracts 47, curriculum 11, extraction 82,
identity 10, learner_profile 31, learning_plan 40, review 10, tutoring 19.
**281 testes aprovados**, mais **3 regressões adicionais aprovadas** após a sua
adição (campos obrigatórios da métrica, defer sem sessão e alteração de contexto):
**284 testes distintos no total**, dos quais 14 novos de adaptação. A primeira
passagem isolada de learning_plan também passou. `git diff --check` sem erros.
Tudo é evidência sintética offline; nenhum critério de aceitação foi fechado.
