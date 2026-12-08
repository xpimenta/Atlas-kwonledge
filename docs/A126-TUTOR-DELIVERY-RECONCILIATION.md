# Action 126 — Reconciliação da tutoria e entrega

Baseline: `8c1072d`. Alteração local dos contratos A00/A05, sem infraestrutura,
transporte, deployment, investigação WhatsApp ou operação semântica nativa.

## Evidência e defeito

Fonte: brief do utilizador de 2026-12-08. Action 125 é **evidência runtime parcial
reportada**: parou antes da primeira pergunta ao aprendiz. Não foram fornecidos
logs/artefactos dessa execução neste repositório, versão ou provider; não houve
auditoria independente. O estado interrompido e os artefactos não foram alterados.

O defeito integrado é reproduzível na ordem do código baseline: A00 exigia um
checkpoint de espera A05, enquanto A05 exigia o ID da entrega para o publicar.
O teste integrado fornecia esse ID antes do efeito outbound e mascarava o ciclo.
A correção faz o ID chegar a A05 apenas após o envio e a observação de entrega.

## Contrato e recuperação

1. A05 valida o resultado contra o pacote original e a progressão e persiste uma
   preparação imutável por predecessor (`.prepared.json`). Inclui digest do
   pacote original e da entrada de tarefa, execução exata (sessão, aprendiz,
   objetivo e plano), predecessor e sessão A00. Ainda não há ID, exposição ou
   checkpoint de espera. A05 mantém autoria e validação pedagógica.
2. A00 recupera a preparação e verifica o vínculo ao pacote da tarefa concluída.
   `prepared-question` e `prepared-message` distinguem participação das demais
   mensagens visíveis. `prepare_message` autoriza o efeito sem exigir entrega.
3. `dispatch` volta a verificar autoridade e orçamento atuais, persiste a claim e
   chama o transporte existente uma vez. Resultado incerto não autoriza reenvio.
   Só o adaptador autenticado pode fornecer um recibo real a `observe`.
4. Após entrega, `finalize_tutor_delivery` verifica novamente autoridade e tempo;
   A05 publica o turno e A00 recupera/verifica o checkpoint exato. Participação
   entra em espera; explicação, exemplo, feedback e adaptação voltam a tutor.
   Marcadores internos e contratos históricos continuam disponíveis.
5. Respostas externas antecipadas correlacionadas são persistidas no efeito sem
   consumo A05. Uma citação cujo ID de envio ainda é desconhecido fica pendente
   de confronto com o recibo; se não corresponder, conserva-se como evidência
   sem consumir a pergunta. São libertadas apenas após verificar a espera correta. Reinício
   recupera a preparação e/ou recibo e repete apenas a finalização determinística.
   Uma publicação A05 seguida de falha A00 não regenera conteúdo nem reenvia.
   Se a libertação falhar depois da publicação A00, repetir a finalização com o
   último receipt. Duplicados exatos não avançam; conflitos bloqueiam.

Medições desconhecidas continuam `null`. A preparação preserva os tempos observados
na produção do conteúdo; o recibo A00 conserva separadamente os tempos da entrega
para finalizar o turno A05 sem retrodatá-lo. A00 mede a espera a partir dessa
observação de entrega.
Se uma resposta anteceder essa observação, o intervalo impossível de medir fica
unknown. Não se atribui tempo de espera à geração nem se infere tempo ativo.

Mantém-se o escritor único de confiança, sem transação distribuída com o canal.
A autenticidade do recibo é responsabilidade do adaptador, não inferência a partir
de uma string ou atestação. Atestações sintéticas mantêm a proveniência anterior.
Não há alegação de exactly-once, confidencialidade ou validade pedagógica nativa.

## Saída não entregue da Action 125

O relato torna plausível conservar o resultado semântico; não estabelece que os
bytes disponíveis sejam seguros para reutilização. Sem acesso aos artefactos,
a reutilização concreta fica **não verificada**. Não foi iniciada continuação.

Numa continuação separadamente autorizada, recuperar primeiro os bytes da resposta
e do pacote original, verificar digest, esquema, conteúdo A05, aprendiz, objetivo,
plano, sessão e predecessor exatos, custódia e ausência de entrega ou finalização
conflitante. A ausência de recibo, isoladamente, não prova ausência de envio.
Obter execução/autorização atuais e orçamento cumulativo medido suficiente antes
de qualquer efeito. Nunca renovar o orçamento por inferência nem retomar ou editar
o estado interrompido da Action 125 para contornar os controlos.

A preparação agora fica vinculada à sessão A00: não pode ser transplantada para
outra sessão ou execução. Se a nova autorização mudar os vínculos ou o pacote,
não afirmar que a resposta antiga passou a pertencer ao novo pacote. Só reutilizar
os bytes sem nova semântica quando todos os vínculos originais forem verificáveis
e compatíveis com a continuação autorizada; caso contrário parar e pedir uma
disposição explícita, sem regeneração automática da pergunta. A alteração atual
não acrescenta importador nem migração de artefactos da Action 125.

## Verificação e aceitação

Regressões focadas antes da verificação completa: orquestração e ciclo contínuo.
O ciclo sintético A00 → A05 → A06 → A03 → A04 usa custódias separadas e só publica
A05 após outbound. Inclui envio incerto sem reenvio, reinício real de processo
entre entrega e finalização, falha após publicação A05, respostas antecipadas,
duplicados/conflitos, revogação, orçamento expirado e ausência de exposição prévia.

Resultado final: **368 testes aprovados** numa execução completa e serial por
pasta: assessment 45, contracts 47, curriculum 11, extraction 82, identity 11,
learner_profile 54, learning_plan 52, orchestration 26, review 10 e tutoring 30.
As regressões focadas anteriores passaram (orchestration 26 e continuous execution
8); a suite final inclui também as duas regressões posteriores sobre citações
antecipadas sem correlação confirmada e tempos de preparação desconhecidos.

Comando de cada módulo: `.venv/bin/python -B -m unittest discover -s tests/<módulo> -q`,
sem paralelismo entre módulos. Os 33 schemas passaram em
`Draft202012Validator.check_schema`; `pip check` não encontrou dependências
incompatíveis e `git diff --check` passou. Não houve execução semântica nativa,
ensaio de canal ou alteração dos artefactos Action 125.
Todos os critérios de aceitação anteriormente abertos permanecem abertos,
incluindo runtime nativo, aprendizagem, confidencialidade e produção.
