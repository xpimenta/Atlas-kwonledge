# Action 077 — Vinculação do escopo de diagnóstico

Baseline: `a393752e53347df8fd91737ca120ba7afdc3e50e`.
Implementação e verificação offline em 2026-12-03. Artefactos Action 071
intencionalmente externos ao repositório, sem acesso, cópia ou alteração nesta ação.
Nenhuma execução nativa, aquisição de conhecimento, instalação, deployment,
commit, push, mensagem externa ou despesa.

## Alterações e decisões de contrato

O [assessment 0.2.0](../contracts/assessment/assessment-0.2.0.schema.json)
substitui as constantes de competência/aprendiz/objetivo por um vínculo autorizado
explícito. Identidade e autorização operacional continuam em 0.1.0; o contrato de
avaliação 0.1.0, os artefactos históricos e o exemplo de fala permanecem preservados.
As definições de itens, critérios e pontuação são reutilizadas do schema histórico.
Usa-se 0.2.0 porque a competência passa de uma string constante para o objeto
curricular existente e a autorização de escopo é obrigatória; não é uma mudança
compatível para uma atribuição 0.1.0, que continua a ser aceite como antes.

A [API/CLI existente](../contracts/assessment/diagnostic.py) recebe uma autorização
de escopo separada e confiável, com atribuição, titularidade, competência, referências
exatas de conhecimento/currículo e autorização curricular completa. A igualdade
exata impede trocar o objetivo ou introduzir referências de outro objetivo com um
grant genérico. O currículo antigo não contém titularidade de aprendiz: a autorização
explícita de destino vincula aqueles receipts ao objetivo autorizado, preservando a
origem. Não se deduz competência a partir de título ou palavras-chave.

Antes de entregar contexto a um turno semântico, verificam-se autorização atual,
competência, âmbito curricular, conjunto de objetivos, ligação ao conhecimento e
digests. Um item fora dos objetivos autorizados é recusado antes de congelar o
resultado da geração. O helper não pode inspecionar um item ainda não gerado:
a prevenção anterior ao turno limita o contexto aos objetivos autorizados; a saída
nativa continua sujeita aos controlos existentes e de pertença ao conjunto.

A reutilização pública aplica `authorization.reuse_public`, sem alterar o contrato
de identidade. Exige grant `knowledge.reuse` atual, referência pública validada,
reutilização autorizada, aplicabilidade explícita ao objetivo e hash exato. Revalida
em leitura, processamento, persistência e recuperação. A classe do conhecimento
continua `authorized-public`, com proveniência original; a avaliação continua
`authorized-synthetic`. Não há conversão da origem pública em dados sintéticos.

O [objetivo preparado](../agents/a06-independent-assessor/skills/diagnose-competency/examples/image-goal-registry.json)
é `synthetic-a` / `ai901-image-a`, classificação de imagens AI-901. Este registo é
material de preparação em código-fonte, sem inscrição automática no runtime.
O [guia de execução](../agents/a06-independent-assessor/skills/diagnose-competency/EXECUTION.md)
especifica como o Atlas Lab deverá resolver principal, registo atual, caminhos,
receipts, autorização de reutilização e proveniência Action 071 e verificar a
linhagem existente sem repetir etapas semânticas do pipeline.

Geração, três respostas curtas, rubrica congelada, correção, seis pontos, limiares,
publicação, recuperação e descriptor A03 conservam o percurso existente. Não se
introduziu framework, dependência, classificador ou camada semântica adicional.
A03 continua sem implementação.

## Verificação

As regressões cobrem fala compatível em 0.2.0, contexto sintético de classificação
de imagens, competência incompatível, objetivos extra, troca de atribuição ou
receipts entre objetivos, titularidade, revogação, caminhos seguros, autorização
pública ausente/inaplicável, hash incorreto, preservação da classe/proveniência e
revalidação na recuperação. Uma passagem CLI verifica a linhagem A02 completa de
uma fixture pública simulada e a exigência da autorização separada.

O contexto de imagem é um test double controlado e explicitamente simulado.
Não representa os artefactos Action 071 nem demonstra que existem três itens
defensáveis. O exemplo histórico de fala reproduz exatamente o JSON guardado em
0.1.0: 3/6, 50%, Básico. Os testes não alteram artefactos existentes.

Passaram **177 testes**: assessment 25 (14 históricos e 11 novos), identidade 10,
currículo 3, revisão 10, extração 82 e pesquisa/contratos 47. A comparação do JSON
histórico de fala também passou. `git diff --check` não apresentou problemas.
Os comandos são os existentes:
`.venv/bin/python -B -m unittest discover -s tests/<suite> -p 'test_*.py'`.

## Limitações e menor passo seguinte

O chamador confiável continua responsável por autenticar principal, autorizações,
callbacks, registo atual e evidência de runtime. Igualdade e hashes garantem vínculos,
não autenticidade, correção semântica, novidade, confidencialidade ou eficácia
pedagógica. Não se estabeleceram domínio, retenção ou prontidão para exame.
A revisão reutiliza o contrato curricular AI-901 existente; não acrescenta suporte
a outros exames.

A suficiência do conhecimento validado para três itens será julgada na geração
nativa do próximo ensaio. Se não existir, registar **insufficient coverage**, com
referências e lacunas, e parar sem gabarito ou nota; não inventar conteúdo nem
repetir aquisição/validação. Não há resultado de insuficiência fabricado nesta ação.

**AC-002, AC-003, AC-004, AC-011 e AC-012 continuam abertos.** Nenhum critério de
aceitação ou limiar foi alterado. O menor passo seguinte é o ensaio nativo sintético
no Atlas Lab, resolvendo e verificando os artefactos Action 071 conforme o guia,
antes de decidir se a cobertura permite congelar os três itens.
