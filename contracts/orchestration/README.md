# Operational State 0.1.0 — Action 103

Contrato independente em operational-state-0.1.0.schema.json; helper offline em
coordinator.py. Um assignment representa apenas a passagem inicial A06 0.3.0 →
A03 0.1.0 → A04 0.1.0. Sem scheduler, broker, engine, API externa ou modelo.
O schema verifica estrutura; o helper verifica papéis, compatibilidade e transições.
Os especialistas continuam a verificar suficiência semântica e cobertura.

`start`, `eligible`, `change`, `checkpoint`, `restore`, `observe_adaptive` são a API.
Eventos têm id, kind, actor, reason, payload; a autenticação destes campos compete
ao chamador confiável. Kinds: authorize, prepare, delivered, interrupt, resume,
block, complete. Não há transição retry, unblocked ou criação de objetivo.
Dependências, pending_authorizations, blockers e interruption_reason bloqueiam
preflight. Entrega not-sent/uncertain/delivered é distinta de completion
pending/verified; output guarda o último handoff e history preserva os anteriores.
O avanço A03 deixa a conclusão do assignment pendente até A04. A04 não inicia A05.

Reutiliza identity authorization, profile.verify_assessment, recuperação de
profile.complete/plan.complete/adaptive.complete e publication com hashes,
colisões sem overwrite e read-back. Callbacks semânticos de recuperação falham
sempre: ausência de publicação exige intervenção. Versões não compatíveis param.
A recuperação adaptive reconhece um resultado publicado, incluindo defer, sem
habilitar os consumidores históricos. Com assignment_id explícito, devolve também
estado deferred/blocked persistível pelo mesmo checkpoint, sem simular uma delegação. Não amplia compatibilidade A05/A06.

Cada evento aceite deve ser persistido antes do próximo efeito. Checkpoints têm
revisão e parent receipt exatos, publicação imutável por assignment/revisão.
O operador conserva o último receipt confiável. Um único escritor serializa efeitos;
não há CAS distribuído, deteção automática de rollback, autenticação, proteção
contra edição maliciosa coerente ou transação com o envio nativo. Uma colisão
concorrente pára. Preparar antes do envio sacrifica disponibilidade para impedir
reenvio automático numa janela incerta. Exatamente uma execução não é garantida.

O bloqueio só pode ser resolvido num novo assignment explicitamente autorizado,
com referências reconciliadas e histórico anterior conservado pelo operador;
não usar isso para repetir uma operação de resultado incerto. Não existe migração
ou limpeza automática. O contrato não contém identidades reais nem runtime UUIDs.

Executar `.venv/bin/python -B -m unittest discover -s tests/orchestration -v`.
Fixtures são simulações offline, sem inferência sobre qualidade pedagógica.

## Continuous conversational boundary

`conversation.Conversation` records one opt-in A04 0.3.0 learning cycle.
A serialized, trusted operator/adapter supplies current authorization, native
observations and existing artifact verifiers. Specialist packets stay in their
custody. The ledger contains exact references and immutable checkpoints and
deduplicates authenticated replies against the outstanding question. Callbacks
are the boundary to native effects. The contract does not install or run the
WhatsApp connection. See the [native guide](../../agents/a00-orchestrator/skills/coordinate-learning/CONVERSATIONAL-EXECUTION.md).

Action 124 adds identity 0.2.0 goal lifecycle operations to this same boundary.
`create_goal`, `list_goals`, `select_goal`, `suspend_goal`, `resume_goal` and
`complete_goal` append durable identity registry revisions. `select_goal`
interrupts an active interaction before changing the selected assignment and
preserves its goal-indexed checkpoint for `restore_goal`. `start` and `resume`
reject a second active session for the same learner across registered goal
assignments. Assignment IDs cannot be reused across learner/goal bindings. One
serialized trusted writer remains required.

Action 126 separates A05 prepared semantics from A00 outbound effects and A05
checkpoint publication. `prepared-question` / `prepared-message` task results
reference durable A05 output; `prepare_message` verifies this against the exact
original task packet. After `dispatch` and authenticated `observe('delivered')`,
`finalize_tutor_delivery` publishes/verifies the A05 checkpoint before waiting or
advancing. Restart replays finalization, never semantics or uncertain sends.
Early correlated ingress is buffered durably and released only after verification.
Duplicate receipts are idempotent; conflicting evidence fails closed. Native
receipt authenticity remains the trusted serialized adapter's responsibility.
