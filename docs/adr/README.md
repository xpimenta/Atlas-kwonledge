# Architectural Decision Records

ADR-001–009 e Context Engineering seguem como propostas técnicas. ADR-010 regista a direção aprovada na Action 046.1. ADR-011 regista o requisito multiaprendiz aprovado na Action 051.A. A Foundation aprovada permanece vigente.

| ID | Decisão ou proposta | Motivação |
|---|---|---|
| ADR-001 | Git como fonte canônica de definições versionáveis | Revisão e reprodutibilidade |
| ADR-002 | OpenBot como runtime | Explorar mecanismos nativos |
| ADR-003 | Agent as Code | Manifestos e instruções declarativas |
| ADR-004 | Stateful Agent, Stateless Session | Recuperação de estado e controle de contexto |
| ADR-005 | Contratos e artefatos persistentes | Evitar depender de conversas |
| ADR-006 | Preservar contexto original das atribuições | CR-011 |
| ADR-007 | Gestão de Skills pelo mecanismo nativo | Evitar divergência das cópias e lockfile |
| ADR-008 | Estado explícito de workflow | CR-012 |
| ADR-009 | Separação de design time e runtime | Privacidade e portabilidade |
| [ADR-010](ADR-010.md) | Execução determinística e verificação semântica independente | Direção aprovada na Action 046.1 |
| [ADR-011](ADR-011.md) | Arquitetura multiaprendiz e isolamento de dados | Requisito aprovado na Action 051.A |

## Context Engineering — proposta
CTX-001: histórico de conversa não é fonte de verdade. CTX-002: novas sessões para atribuições independentes. CTX-003: carregar apenas artefatos necessários. CTX-004: persistir antes de encerrar. CTX-005: transferir por contratos. CTX-006: monitorar janela de contexto separadamente de consumo. CTX-007: dividir tarefas longas em lotes. CTX-008: checkpoints para retomada.

Ainda pendem teste após reinício e isolamento de sessões em workflows/routines.
