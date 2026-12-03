# Action 080 — currículo e avaliação com múltiplas unidades

Baseline revisto: `bef07112faac8f4486c4d9bd15241f9dcbce2742`.
Evidência: revisão do código e regressões offline com dados sintéticos. O contexto
das Actions 079 e 079.A foi fornecido pelo operador.
Nenhum artefacto Atlas Lab foi consultado. Este documento não habilita execução.

## Resultado anterior e limites

Action 079 interrompeu corretamente o diagnóstico A06: uma unidade aprovada não
sustentava três itens defensáveis. Action 079.A inspecionou três candidatos ainda
não validados da Action 068: atribuição automática de categorias, distinção entre
gatos e cães, e categorias comida/brinquedo/eletrodoméstico limitadas ao tutorial.
Nenhum demonstrou cobertura individual suficiente; adequação conjunta por provar.
Nenhuma destas observações equivale a aprovação A02.

## Desenho da Action 080

Manter publicação atómica e revisão individual. Evoluir curriculum-map para 0.2.0,
com 1–4 referências exatas a unidades publicadas, sem alterar 0.1.0 ou exemplos.
Uma autorização independente deve fixar todo o conjunto, competência e objetivos;
cada contribuição deve listar as unidades que a sustentam. Preservar por unidade
a revisão, evidência, limitações, proveniência, lacunas e contradições não resolvidas.
Conservar pré-requisitos e cobertura partial/uncovered; contagem não prova adequação.

Reutilizar publication.py para verificar integralmente cada cadeia antes da projeção
semântica. Rejeitar referências duplicadas, revisões concorrentes da mesma unidade,
unidades não aprovadas, autorização ausente e competência incompatível. Revalidar
permissões atuais de reutilização pública para cada referência, inclusive na retomada.
Identidade 0.1.0 conserva titularidade e operações; hashes não autenticam o operador.

O desenho prevê uma evolução compatível no A06 com referências exatas por item e por
critério, limitadas aos suportes da contribuição autorizada. A verificação estrutural
não demonstra suporte semântico. Preservar três respostas curtas, dois critérios
binários por item, denominador seis, rubrica congelada, autoridade A06, separação
do gabarito, publicação imutável e recuperação. Insuficiência interrompe sem nota.

## Guia para futuro ensaio autorizado

1. Numa ação Lab separadamente autorizada, rever cada candidato restante com
   validate-knowledge, contra evidência autorizada, sem aprovação automática.
2. Publicar apenas decisões aprovadas individualmente; conservar recibos exatos.
3. Autorizar um conjunto limitado para uma competência e verificar todas as cadeias,
   escopo e direitos atuais antes de um único turno nativo build-curriculum.
4. A02 explicita contribuições, suportes, lacunas, pré-requisitos e contradições.
5. A06 decide se há suporte para três itens e todos os critérios. Caso contrário,
   parar sem perguntas ou nota. Se suficiente, congelar rubrica antes das respostas.
6. Verificar retomada e integridade, sem implementar A03/A05 ou fechar aceitação.

## Action 080.A — implementação A02 em código-fonte

A02 implementou o currículo 0.2.0 em `contracts.curriculum.multi_unit` com
1–4 unidades publicadas individualmente, autorização independente do conjunto,
competência/escopo exatos, suportes por contribuição e identidade 0.1.0.
Reutiliza a verificação completa de `publication.py` e a persistência atómica
existente. Reconstitui entradas originais e verifica permissões atuais em cada
preparação, publicação e recuperação, incluindo reutilização pública por unidade.
Preserva registos validados, qualificadores, limitações, pré-requisitos, lacunas e
contradições de origem; exige declaração das contradições conjuntas não resolvidas.

Contratos, fixtures e helpers 0.1.0 permanecem intactos. `build-curriculum` 0.2.0
tem guia nativo atualizado e cópia histórica do guia 0.1.0.

Limites: adequação semântica, completude de contradições, atualidade das entradas
confiadas e autenticação do operador não são demonstradas por hashes ou schema.
Mantém-se cobertura partial/uncovered e limite de 128 KiB por artefacto. Não houve
acesso a Atlas Lab, execução nativa, deployment, commit, push ou despesa.
Todos os critérios abertos, incluindo AC-002/003/004/011/012, permanecem abertos.

Validação offline 080.A: suite completa com **185 testes aprovados** (177 existentes
mais 8 regressões novas); verificação final do grupo curricular com **11 aprovados**.
As regressões usam cadeias sintéticas em diretórios temporários, incluindo unidades
complementares de entrada/saída, flags de contradição preservados, reutilização
pública revogada, adulteração, colisões e recuperação CLI num processo novo.
`git diff --check` sem erros. Nenhuma execução semântica nativa foi realizada.

## Action 080.B — implementação A06 em código-fonte

A avaliação 0.3.0 consome o currículo 0.2.0 verificado e reutiliza a verificação
A02 de todas as unidades. A atribuição e a autorização vinculam o currículo
exato, o aprendiz, o objetivo, a competência e as referências das unidades.
Cada item e critério exige um excerto literal de uma das unidades de suporte
da contribuição. A evidência para A03 preserva lacunas, limitações e contradições.

O diagnóstico conserva três itens, dois critérios binários por item, rubrica
congelada, gabarito separado, pontuação determinística sobre seis e recuperação
sem repetir a geração ou a correção. Os contratos históricos permanecem
compatíveis. Cobertura insuficiente impede perguntas e nota.

A suite completa passou com **191 testes offline**, incluindo as seis novas
regressões do A06. A implementação está concluída em código-fonte. A execução
nativa, a suficiência semântica, a confidencialidade efetiva do gabarito e a
aceitação formal continuam por verificar. O próximo passo é o ensaio
multiunidade no Atlas Lab, mediante autorização própria, seguindo o procedimento
acima e o [guia de execução do A06](../agents/a06-independent-assessor/skills/diagnose-competency/EXECUTION.md#action-080b--subsequent-authorized-multi-unit-experiment).
Todos os critérios de aceitação que estavam abertos permanecem abertos.
