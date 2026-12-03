# Action 075 — Diagnóstico independente A06

Atualização posterior: a [Action 077](A06-DIAGNOSTIC-SCOPE-BINDING.md) acrescenta
assessment 0.2.0 e autorização explícita de escopo, preservando este exemplo e o
contrato 0.1.0. A suficiência dos artefactos Action 071 para três itens será
estabelecida no ensaio nativo subsequente.

Baseline: `65d55e61e33656c740cabd9d559b14bb99f6b82e`.
Verificação local em 2026-12-03. Incremento implementado e testado offline;
execução semântica OpenBot **não executada**. Não foram efetuados commit, push,
deployment, mensagens externas, novas instalações ou despesas.

## Capacidades implementadas

A06 dispõe de [instruções](../agents/a06-independent-assessor/AGENTS.md),
[manifesto](../agents/a06-independent-assessor/agent.json) e skill
[diagnose-competency](../agents/a06-independent-assessor/skills/diagnose-competency/SKILL.md).
A06 continua a deter a autoridade sobre as notas. A implementação não cria perfil,
características do aprendiz, estratégias, ensino ou agentes A03/A04/A05.

A [API e CLI](../contracts/assessment/diagnostic.py) reutilizam autorização de
identidade 0.1.0, verificação de toda a linhagem A02, validação de schemas,
publicação sem substituição, leitura de confirmação e comparação de bytes no replay.
Aprendiz e objetivo são explícitos em cada documento persistido:
`synthetic-a` / `ai901-a`. O registo atual é novamente consultado antes de acesso,
processamento semântico e persistência. A revogação entre fases bloqueia a operação.

A CLI prepara entradas autorizadas e recebe os resultados JSON dos turnos nativos
A06. A geração original e a correção por significado pertencem ao modelo nativo,
segundo prompts versionados; Python valida a estrutura e agrega pontos. Não existe
classificador por palavras-chave, adaptador de fornecedor, motor semântico Python,
novo framework ou invocação externa. A ligação funcional dos turnos nativos no
ambiente alvo continua por executar; não há ferramenta OpenBot disponível nesta
sessão para a demonstrar.

## Decisões pedagógicas

Foram revistos os papéis aprovados, os requisitos pedagógicos, AC-011/012 e
ADR-011/012. A fixture curricular existente oferece uma unidade sobre transcrição
de uma gravação. A aprovação A02 nesta fixture é **simulada**; não equivale a uma
unidade aprovada por execução semântica real. O teste mantém esse rótulo em todos
os resultados e evidências. Uma execução real exige proveniência e validação no
runtime estabelecidas pelo chamador autorizado.

O currículo é parcial: reconhecimento/transcrição tem contribuição, síntese de
fala não tem. Assim, nenhuma pergunta avalia síntese como conteúdo coberto. Os
pré-requisitos, limitações, qualificadores e lacunas da unidade continuam disponíveis
na geração nativa; não se presume cobertura global a partir de uma contribuição.

| Dimensão | Pergunta do exemplo | Expectativa fixada previamente |
|---|---|---|
| Recordação | Identificar a capacidade que transcreve uma gravação e o seu resultado | Reconhecimento de fala + transcrição textual |
| Compreensão | Explicar a transformação entre entrada e saída | Fala representada em texto + relação com o enunciado original |
| Aplicação | Escolher a operação para obter um registo escrito de uma gravação e justificar | Reconhecimento sobre a gravação + adequação da transcrição à necessidade |

As perguntas técnicas são em inglês. São respostas curtas, com dois critérios
binários por pergunta, um ponto por critério. A justificação evita tratar uma
simples escolha correta como demonstração suficiente de compreensão/aplicação.
A aplicação é transferência próxima e limitada; três itens não provam que uma
explicação correta não foi memorizada. Não existe conclusão empírica sobre essa
distinção neste incremento.

O gabarito e os critérios são publicados antes da avaliação e das respostas.
A projeção apresentada ao aprendiz contém apenas identidade, instruções,
perguntas e digest do gabarito. Não contém respostas esperadas, critérios ou
suporte. A06 não carrega contexto do tutor. Se surgir ambiguidade, não se adapta o
gabarito às respostas: interrompe-se a conclusão, preservam-se artefactos e
consulta-se A02. A separação é lógica, sem prova de confidencialidade no runtime.

## Contratos e entrega a A03

O [schema 0.1.0](../contracts/assessment/assessment-0.1.0.schema.json) define
`assignment`, `item`, `key`, `keyset`, `assessment`, `responses`, `grading`,
`result`, `competency-evidence` e `handoff`. Todos os documentos de avaliação
persistidos transportam o vínculo de identidade existente e o ID da atribuição.
O gabarito liga-se ao digest da atribuição, a avaliação ao gabarito, as respostas
à avaliação e a correção ao gabarito/respostas exatos. Conhecimento e currículo
referenciam versões imutáveis e verificadas.

O resultado regista pontuação por item, dimensão, objetivo, resposta ausente,
critérios satisfeitos/não satisfeitos, excertos e justificação. O total tem
sempre denominador 6, incluindo respostas ausentes a zero. Os limiares internos
existentes classificam apenas esse desempenho imediato; não são notas oficiais.

A evidência mantém `coverage=partial`, `mastery=insufficient-evidence`,
`retention=not-assessed` e `reasoning=not-separately-assessed`, mesmo com nota máxima.
Não infere retenção de uma avaliação imediata nem atribui traços ao aprendiz.

A entrega exata é um descriptor local `AssessmentCompleted` conforme `handoff`:
versão, autoridade A06, atribuição, vínculo e referências/digests de `result` e
`competency-evidence`. Não foi enviada uma mensagem. A03 deverá reautorizar a
leitura, verificar ambos os hashes e schemas, confirmar vínculos e proveniência,
e interpretar somente essas observações. Deve preservar as notas de A06, as
lacunas e o rótulo de simulação. O handoff não transporta o conteúdo do gabarito.
A implementação de A03 não faz parte deste incremento.

O [procedimento executável](../agents/a06-independent-assessor/skills/diagnose-competency/EXECUTION.md)
detalha entradas, comandos, prompts, falhas, recuperação e a passagem a A03.

## Exemplo sintético e testes

O [exemplo](../tests/assessment/example.py) reutiliza a fixture curricular A02 e o
registo de identidade históricos sem os alterar. Define antecipadamente:

- Resposta correta de recordação: 2/2.
- Resposta incorreta de compreensão: 0/2.
- Resposta parcialmente correta de aplicação: 1/2.

Resultado: **3/6, 50%, Básico**, com evidência insuficiente para domínio e sem
medição de retenção. O [output guardado](../tests/assessment/fixtures/example-0.1.0.json)
é reproduzível e identifica `native_execution=not-executed`. As expectativas e os
substitutos controlados de geração/correção são testes de software, não evidência
de qualidade semântica ou desempenho de um aprendiz real. O workspace temporário
é removido após o exemplo.

Verificação com o ambiente `.venv` já existente, sem instalar dependências:

| Suite offline | Testes | Resultado |
|---|---:|---|
| A06 assessment | 14 | Passaram |
| Identity | 10 | Passaram |
| Curriculum | 3 | Passaram |
| Review | 10 | Passaram |
| Extraction | 82 | Passaram |
| Research contracts | 47 | Passaram |
| Total | **166** | **Passaram** |

Comando aplicado a cada diretório:
`.venv/bin/python -B -m unittest discover -s tests/<suite> -p 'test_*.py'`.
As regressões A06 incluem autorização negada/revogada, troca de titularidade,
limites de escopo, pontuação/denominador, respostas ausentes, perguntas/critérios
sem suporte, objetivo não coberto, ambiguidade declarada, separação do gabarito,
excertos fabricados, integridade de contexto/gabarito/respostas/resultado,
substituição recusada, passagem CLI e recuperação sem repetir semântica.
São exercitadas interrupções após gabarito antes da projeção e após resultado
antes da evidência. Os contratos, fixtures e artefactos anteriores foram preservados.

## Limitações e menor passo seguinte

Os testes não estabelecem correção semântica, novidade das questões,
confidencialidade, autenticidade de principal, isolamento entre modelos ou eficácia
pedagógica. Excertos e hashes estabelecem vínculos; não provam suporte semântico
nem autoria e não impedem um escritor autorizado de substituir coerentemente uma
cadeia inteira. A proveniência/status e os callbacks/registo atuais dependem do
chamador confiável; os receipts devem ser guardados no estado autorizado da tarefa.
O exemplo prova recuperação local por processo e não recuperação numa nova sessão
ou reinício completo de OpenBot. Retenção, adaptações, agendamento e avaliações
reais continuam fora do âmbito.

**AC-002, AC-003, AC-004, AC-011 e AC-012 continuam abertos.**

Menor passo seguinte: um ensaio nativo A06 autorizado em Atlas Lab, sem despesa
adicional, usando uma unidade e currículo realmente validados nesse runtime.
Congelar itens/rubrica antes das respostas sintéticas, comparar os julgamentos
com expectativas predefinidas e verificar o handoff e a retomada. Manter síntese
fora das perguntas enquanto não existir cobertura validada; não implementar A03
nem medir retenção nesse ensaio inicial.
