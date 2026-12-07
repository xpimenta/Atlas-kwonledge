# Action 122 · Orquestração do MVP conversacional

Baseline verificada `1a4655ea053e15ca08f1fcf5fc8ca18fef11f915`.

## Evidência e investigação

A Action 121 é evidência parcial reportada do runtime OpenBot. No relato
fornecido pelo operador em 2026-12-06, o item gerado pedia uma definição e não
produzia evidência para o construto prospetivo que exigia identificar a carga
de trabalho e indicar rótulos de categoria adequados. A geração não recebia
os requisitos de cobertura usados na seleção. A versão, o provider, os eventos
e os artefactos do ensaio não foram verificados de forma independente. Preservam-se
os artefactos e as métricas históricas.

A revisão do upstream público em 2026-12-06 limitou-se à mensagem, à entrega,
aos tempos e à continuação. O tipo `InboundMessage` fornece ID estável e ID de
mensagem citada opcional, sem timestamp próprio obrigatório. O tempo de receção
tem de vir do relógio observado no adaptador. O upstream descreve agrupamento
de mensagens em rajadas, armazenamento de mensagens e confirmação incerta de
`messaging_post` no WhatsApp. O código de entrada consultado é uma interface
interna; a sua disponibilidade na versão instalada para o agente ainda requer
verificação. [Tipo de evento](https://github.com/nightly-labs/openbot/blob/main/src/backend/messaging/messaging-types.ts) ·
[Mensagens e confirmação](https://github.com/nightly-labs/openbot/blob/main/docs/architecture/channels-and-messaging.md) ·
[Integração WhatsApp](https://github.com/nightly-labs/openbot/blob/main/docs/messaging.md)

O upstream distingue a tarefa assíncrona da mensagem entre agentes. Uma tarefa
mantém agente/workspace e pode retomar no arranque; as permissões de
`start_task` e `await_event` dependem do tipo de thread. O desenho devolve
controlo após preparar o checkpoint de espera e retoma por novo evento
autenticado, sem rotina periódica nem espera do modelo em segundo plano.
[Threads e tarefas](https://github.com/nightly-labs/openbot/blob/main/docs/architecture/agents.md)

## Implementação e limites

A00 integra os contratos existentes na fronteira do adaptador autenticado.
Regista revisões e revogações, prende cada tentativa à atribuição e ao plano,
guarda o pacote e o digest antes da tentativa e associa as respostas ao ID
exato da mensagem, ao participante e ao checkpoint. O estado distingue fila,
entrega, espera, incerteza, interrupção e conclusão. O limite temporal usa o
tempo decorrido desde o início da tutoria observado pelo runtime. Os intervalos ativos e
de espera só são contabilizados com observações. A sequência é limitada a um
ciclo; novos ciclos ou intervenções exigem nova decisão do operador.

A06 projeta apenas objetivo, construto e regras de inclusão e exclusão a partir
do plano adaptativo verificado. O digest cobre a projeção no pacote contínuo.
Se o objetivo não tiver evidência de suporte ou o gerador devolver `null`,
a geração para. Seleção independente, rejeição de membership vazia e freeze
pré-resposta mantêm-se. Os pacotes históricos e de correção conservam os
formatos e instruções anteriores.

[Guia nativo](../agents/a00-orchestrator/skills/coordinate-learning/CONVERSATIONAL-EXECUTION.md).
Todos os critérios de aceitação em aberto permanecem abertos. Sem deploy,
execução nativa, comunicação com aprendizes ou medição de eficácia nesta ação.
