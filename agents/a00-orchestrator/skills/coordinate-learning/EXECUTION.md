# Ensaio nativo preparado — não executado

Obter autorização separada antes de instalação, dispatch ou despesa. Não usar
produção, dados reais nem aceder a artefactos Atlas Lab nesta Action.

1. O operador escolhe identidades laboratoriais autorizadas A00/A06/A03/A04,
   confirma versão/provider, contexto principal, acesso aos ficheiros e ferramenta
   nativa disponível. `send_message` tem evidência reportada parcial; não assumir
   assinatura, descoberta, entrega garantida ou exactly-once. `openbot.start_task`
   foi reportado no contexto principal; não o confundir com mensagem a identidade
   persistente. Se o mecanismo necessário não estiver disponível, parar.
2. Usar um objetivo sintético EXISTENTE, registry atual e principal autenticado,
   AssessmentCompleted 0.3.0 publicado por A06 e referências exatas autorizadas.
   A06 confirma cobertura suficiente; lacunas/questões ambíguas suspendem o ensaio.
   Se for necessário gerar outra avaliação, isso exige autorização própria fora
   deste percurso. Não reiniciar o ciclo da Action 102.
3. `start(root, registry_callback, principal, assignment_id, handoff)` e
   `checkpoint(...)` produzem estado e receipt. Guardar o receipt mais recente
   num registo do operador; não escolher o checkpoint pelo nome mais alto.
4. Registar `authorize`: authority contém assignment_id, binding, agent_id,
   input_sha256=sha(encode(input)), dispatch=true, expenditure=false,
   strategic_change=false. São declarações do operador autenticado, nunca do modelo.
   Uma eventual despesa requer autorização separada antes de qualquer mensagem.
5. `eligible(...)` produz o packet sem o enviar. `change(... prepare ...)` e
   checkpoint ANTES de enviar; anexar receipt ao packet. Enviar uma única mensagem
   nativa a A03 com assignment_id, vínculo, referência exata, skill e limite de um
   turno sem delegação. A03 usa o contrato inicial 0.1.0 e mantém notas A06.
6. Registar delivered apenas com observação atribuída, nunca ao receber “queued”.
   Registar complete com handoff A03 exato. Repetir checkpoint e autorização para
   A04, com IDs de eventos novos. A04 usa plan-learning 0.1.0; fornecer currículo,
   autorização A02, inputs originais e budget autorizado. `verification` de complete
   contém curriculum_reference, curriculum_authorization, inputs, budget, como
   plan.complete. O helper verifica recuperação sem executar o callback semântico.
7. Parar após A04. Comparar hashes, bindings, dois hops e histórico; confirmar zero
   novos objetivos, zero ensino/avaliação adicional e nenhuma alteração de notas.
8. Interromper depois do checkpoint prepare, antes/depois de envio, e depois de
   publicação antes do ACK. Restaurar receipt e autorização atual. Consultar destino
   pelo assignment_id; se publicou, recuperar complete. Sem resultado verificável,
   parar para reconciliação humana. Não reenviar nem repetir semântica automaticamente.
9. Registar evidência nativa e custos separadamente. Não encerrar AC-013/AC-014 com
   estes testes offline; proatividade recorrente e garantias de entrega ficam abertas.

## Action 106 — preflight obrigatório após o relato Action 105

Antes de dispatch, verificar no contexto real de cada destinatário a raiz original
explicitamente autorizada e a disponibilidade de **todas** as dependências
transitivas: registry, autorizações, descritores, inputs originais, currículo,
unidades, avaliações, perfis, planos e receipts requeridos pelo verificador.
Um manifesto ou mensagem recebida não demonstra que o workspace isolado consegue
ler essa cadeia. Parar se falta acesso; pedir a autorização de acesso necessária,
sem transportar artefactos nem criar armazenamento partilhado. Não repetir semântica
para resolver uma falha de acesso. Recuperar os outputs duráveis e reconciliar o
checkpoint pelo receipt exato antes de continuar.

Política permanente: uso normal das contas de subscrição já registadas está
autorizado. Não exigir telemetria independente de faturação nem confirmações
financeiras repetidas para operações cobertas. Nas referências a despesa acima,
a autorização adicional aplica-se a compras, créditos de API pagos ou serviços
faturados separadamente. A autorização de dispatch continua distinta da financeira.
