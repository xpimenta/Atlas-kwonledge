# A00 · ensaio do MVP conversacional

Preparação para um ensaio sintético autorizado. Nenhuma instalação ou execução
nativa fez parte da Action 122.

1. **Preflight.** Confirmar a versão instalada e testar a superfície de metadados
   do WhatsApp Orchestrator. O adaptador de confiança deve fornecer a conexão,
   canal, thread, remetente, ID da mensagem, ID da mensagem citada e hora de
   receção. Usar uma resposta citada à pergunta; a thread, por si só, não identifica
   a pergunta. Confirmar que confirmações de mensagens e resultados de tarefas
   podem ser associados ao mesmo checkpoint. Se o runtime só entregar texto,
   parar. Desativar qualquer resposta final automática para estes eventos
   quando o fluxo já publicar explicitamente (usar `NO_REPLY` se a versão
   instalada o suportar). Confirmar o comportamento com
   uma mensagem sintética antes de abrir o fluxo.
2. **Operador.** Manter um único escritor autenticado e serializado por workspace.
   Usar `Conversation.revise_registry` para ligar a rota nativa a um participante,
   aprendiz, objetivo e atribuição ativa. Conceder separadamente, para o plano
   exato, tutoria, avaliação, mensagens, análise, estratégia e, quando aplicável,
   currículo. Revogar por nova revisão. Fazer os consumidores lerem a identidade
   atual (`registry()[0]['identity']`) e verificarem também as próprias autorizações.
   Validar acesso e custódia transitiva em cada workspace; usar os recibos A04→A05,
   A04→A06, A06→A03 e A03→A04 existentes. Usar `start` com o plano publicado e
   orçamento de execução. Defer ou intervenção nula encerram este percurso.
   Para gerir objetivos, usar `create_goal`, `list_goals`, `select_goal`,
   `suspend_goal`, `resume_goal` e `complete_goal` apenas com autorização explícita
   do operador. Seleção mantém um mapa durável de atribuições por objetivo;
   alternar suspende a interação pendente e `restore_goal` recupera o checkpoint
   quando o objetivo voltar a estar ativo. `start`/`resume` impedem duas sessões
   ativas para o mesmo aprendiz. Os novos objetivos necessitam grants próprios.
3. **Tarefas.** Preparar os pacotes com os consumidores existentes. A00 guarda
   referências e digests dos pacotes custodiados pelos especialistas com
   `prepare_task` e depois `dispatch` regista a tentativa antes de chamar a
   operação nativa. O operador ou a integração usam o contexto que dispõe de
   tarefas nativas, com a identidade destinatária correta. `start_task` executa
   numa thread da própria identidade. Para outra identidade, usar o handoff
   nativo já autorizado e iniciar a tarefa no destinatário. Registar o ID nativo
   com `observe`; queued só confirma fila. Verificar no consumidor e publicar
   com o digest do pacote original. Em `complete_task` fornecer um verificador
   de recuperação que só lê publicações verificadas e devolve o digest, o
   checkpoint de preparação e o ID da tarefa correlacionados. Se faltar publicação,
   parar. Conferir os bytes dos pacotes custodiados antes de os usar.
   A sequência é A05, A06 geração/seleção/correção, A03 análise e A04 adaptação.
   A lacuna verificada pode seguir para A01 e A02 uma vez, ou diretamente para
   A02. A00 bloqueia o ciclo após esse encaminhamento, sem nova tentativa.
4. **Conversação e reconciliação (Action 126).** Depois do único turno semântico
   A05, usar `Session.prepare_output(predecessor, response, timing, session_id)`
   com o `session_id` de A00. A preparação valida o digest do pacote original,
   guarda conteúdo, execução, aprendiz/objetivo, plano e predecessor exatos;
   ainda não publica exposição nem checkpoint de espera. Em `complete_task`, o
   verificador devolve esta referência com `prepared-question` para participação
   ou `prepared-message` para explicação, exemplo, feedback ou adaptação.
   `prepare_message` verifica essa preparação e o digest da entrada da tarefa.
   Não exigir checkpoint de entrega antes de `dispatch`.

   Revalidar autorização atual e tempo cumulativo conhecido antes do envio.
   `dispatch` guarda uma claim antes do efeito. Só depois de evidência real do
   adaptador autenticado chamar `observe(..., 'delivered', native_id, at)`;
   queued ou resultado incerto não significam entrega. Chamar então
   `finalize_tutor_delivery`: A05 publica o turno com o ID real e A00 verifica o
   checkpoint usando os tempos de entrega conservados no recibo, separados dos
   tempos de preparação. Participação entra em espera; outras mensagens voltam a tutor.
   A05 conserva a autoria do conteúdo; A00 conserva a entrega. Para A06, manter
   freeze → prepare_message → dispatch → confirmação → resposta externa.

   `on_message` recebe um único evento autenticado. Uma resposta antecipada
   correlacionada por ID ou responseReference fica durável junto ao efeito,
   sem processamento A05; só é libertada após verificar o checkpoint correto.
   Uma citação recebida antes de conhecer o ID outbound fica por verificar até
   chegar o recibo; se não corresponder, conservar a evidência sem a processar.
   Se houver falha nessa libertação, repetir `finalize_tutor_delivery` com o
   último receipt; a publicação A05 é idempotente. Entregar a A05 o resultado de
   `tutor_response`. Para A06, projetar `answers` para os IDs do instrumento
   congelado e recusar projeções ambíguas. Manter a resposta original.
   Usar uma única mensagem por pergunta/instrumento; parar se divisão ou
   agregação perder correlação. O gabarito permanece sob custódia de A06.

5. **Relógio e recuperação.** Guardar timestamps com fuso desde o início de tutoria observado
   pelo runtime com `tutoring_started`. Medir a execução ativa de A05 com observações do runtime
   e a espera entre confirmação de entrega e receção. A latência de fila ou o
   período sem observação ficam sem classificação. `null` representa uma medição
   desconhecida; se faltar uma medida exigida pelo contrato A05, interromper.
   A00 verifica o limite de tempo desde o início da tutoria antes de novos efeitos
   e não agenda timeout. Depois de uma falha usar `latest` e verificar os IDs,
   publicação, digest e checkpoint exatos. Uma tarefa em fila, um envio incerto
   ou uma publicação já existente nunca disparam nova semântica automaticamente.
   Quando faltar confirmação, reconciliar com evidência nativa ou parar.

   Uma resposta pode usar `responseReference` fornecido separadamente pelo
   adaptador quando não há citação nativa; nunca o tratar como autenticação. Para
   ensaios, `inbound_attested` aceita apenas aprendiz 0.2.0 marcado synthetic e
   regista a atestação do operador como provenance. Não usar essa via para dados
   reais nem rotular valores transcritos pelo modelo como metadados nativos.

A integração de produção ainda exige ligar a entrada autenticada e o retorno
assíncrono da versão instalada, confirmar IDs de mensagem/recibos e relógios e
exercitar falha e reinício no laboratório. O cliente WhatsApp nativo é não
oficial. A política permanente permite o uso normal de subscrições registadas;
compras, créditos API pagos e serviços faturados em separado exigem autorização.

Na recuperação, localizar a preparação A05 em
`predecessor.artifact_path + '.prepared.json'`, verificar bytes/digest e usar
`recover_output`, sem repetir semântica. Reinício entre entrega e finalização
recupera o efeito entregue em A00 e repete apenas a finalização determinística.
Envio incerto exige reconciliação externa; nunca reenvio automático. Recibos
idênticos são idempotentes e recibos incompatíveis bloqueiam a progressão.
Respostas recebidas antes da observação de entrega conservam o instante original;
o intervalo de espera impossível de medir fica desconhecido.

Action 125 permanece interrompida. Uma continuação separada exige nova autorização
explícita, orçamento atual e reconciliação dos artefactos originais; nunca assumir
que o grant ou tempo anteriores continuam válidos. Não modificar o histórico nem
atribuir a atestações do operador o estatuto de evidência nativa.
