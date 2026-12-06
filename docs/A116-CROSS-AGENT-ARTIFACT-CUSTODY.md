# Action 116 — custódia de artefactos entre agentes

Baseline: `1d40c615ca625b245a5571f57c33a6762d0299d4`. Investigação e
implementação offline em 2026-12-06. Sem execução nativa, deployment, serviços,
novas dependências, compras ou alteração de permissões. A política permanente de
subscrições continua aplicável. Todos os critérios de aceitação abertos permanecem
abertos; resultados sintéticos não validam a qualidade semântica.

## Investigação antes da implementação

Fontes primárias consultadas e lidas antes da alteração: upstream OpenBot,
commit `bfc71ea4d0510fe73edcc686162c763e388dddf2` (main, não versão do Lab):

- [README, workspaces e transferências](https://github.com/nightly-labs/openbot/blob/bfc71ea4d0510fe73edcc686162c763e388dddf2/README.md): cada agente tem workspace e conversa próprios; mensagens suportam ficheiros geridos; `Shared/Transfers` contém snapshots e manifests com ownership, destinatários, tamanho e SHA-256. Eliminar agentes pode remover entregas sem outros destinatários.
- [State ownership](https://github.com/nightly-labs/openbot/blob/bfc71ea4d0510fe73edcc686162c763e388dddf2/docs/architecture/structure.md): MailboxStore possui registos e commits; AttachmentFiles possui cópia, limites, hashes, manifests e limpeza. A aplicação publica anexos após o commit da conversa/mailbox.
- [Agentes](https://github.com/nightly-labs/openbot/blob/bfc71ea4d0510fe73edcc686162c763e388dddf2/docs/architecture/agents.md): mensagens identificam o remetente e têm regras próprias de resposta/encaminhamento. A exportação de instância é migração de agentes/estado, não o handoff de evidência aqui necessário.

Isto é evidência documental, não uma verificação do runtime instalado. Antes de um
ensaio autorizado, confirmar a versão e os parâmetros efetivamente expostos pelas
ferramentas nativas. Não editar manifests internos de transferências nem a base de
dados OpenBot. Os relatos de POC-OB-005/012 da skill são evidência experimental
reportada, com garantias de autenticação, recuperação e acesso ainda delimitadas.

A03 histórico (`profile.verify_assessment`, 0.1.0; `longitudinal.complete`, 0.2.0)
confia nos juízos A06, verifica esquemas, identidade, referências e observações,
sem abrir gabaritos nem recalcular classificação. O 0.3.0 introduziu dependência
operacional de `Diagnostic.complete` e do root de publicação de A06.

## Decisão e fronteiras

Usar mensagens/anexos geridos existentes, com um pequeno manifesto de aplicação
(`custody` 0.1.0) que enumera referências exatas. Não criar transporte, base de
dados, broker, root partilhado global ou biblioteca genérica de armazenamento.
A cópia gerida leva somente a projeção autorizada, nunca gabaritos. Os bytes e os
caminhos lógicos são preservados. Os caminhos são relativos à custódia de origem
identificada no recibo; no destino são snapshots dessa custódia, não novas
publicações dos produtores originais. Conflitos de caminho/bytes param, sem
substituição, descoberta ou fallback para o root de outro agente.

A06 executa `custody.issue` no seu limite autorizado, revalidando avaliação,
gabarito, classificação, congelamento e cadeia anterior com os verificadores
existentes. Exige result/evidence já publicados, sem geração semântica. Emite um
recibo imutável, limitado a 256 documentos, com digests, destinatário, principais,
identidades lógicas dos roots e escopo A06. Revalida antes de persistir. Os limites
existentes por ficheiro e colisões imutáveis mantêm-se.

A03 usa `custody.Received`, com root, principal, registo atual e uma função
`trusted_delivery()` fornecida pela integração autorizada. Essa função deve obter
externamente a referência exata do recibo, remetente, destinatário, binding e roots
confiados da mensagem nativa ou de reconciliação explícita pelo operador. Nunca
construí-la a partir de claims do próprio JSON recebido. Um hash não autentica
A06. A API não fornece assinaturas nem um adaptador de autenticação nativa.
A identidade lógica de root não concede acesso ao filesystem.

A03 verifica novamente autorização atual, escopo, reutilização pública, digests,
esquemas, referências exatas entre assignment/assessment/responses/result/evidence,
identidade, lista única dos membros congelados, decisões de inclusão, objetivo,
denominador, observações, somas das notas e aritmética exata da métrica. Resolve o
contexto público transitivo para um pacote semântico completo. Gabaritos permanecem
referências opacas. A verdade da seleção semântica, a abrangência dos critérios,
o congelamento anterior às respostas e a correção da classificação contra a
rubrica são **atestados pela custódia A06**, não reproduzidos por A03. Evidência
procedimental continua sendo atestação separadamente autorizada e não prova
independência, causalidade ou eficácia.

O perfil 0.4.0 é necessário porque acrescenta proveniência de custódia a perfil e
handoff. Avaliação 0.4.0/0.5.0, membership 0.1.0, plano, métricas e perfis históricos
não são migrados. A antiga API 0.3.0 e o guia PROSPECTIVE-0.3.0-HISTORICAL.md são preservados
para compatibilidade e proveniência;
não deve ser usada em contexto A03: a parte que abre chaves pertence a A06.
A04/A05 continuam incompatíveis com o novo perfil; não os executar nem coagir o
handoff para uma versão histórica.

## Guia nativo conciso — preparado, não executado

1. No contexto A06 autorizado, recuperar inputs originais e publicações exatas.
   Chamar `custody.issue(d, handoff, frozen, procedure_or_None, source_root_id,
   recipient_principal, target_root_id)`. Procedure ausente mantém unevaluable.
2. Conferir recibo e autorização de divulgação de cada documento enumerado.
   Confirmar também os limites de anexos da versão instalada; usar lotes
   explicitamente ligados ao mesmo recibo quando necessário, sem novo dispatch
   semântico automático.
   Enviar o recibo e **somente** esses documentos pelos anexos geridos da mensagem
   nativa A06→A03 (ou coordenação A00 autorizada, preservando o emissor original).
   Usar as ferramentas e parâmetros da versão instalada; não fabricar manifests
   OpenBot. Confirmar entrega e acesso aos snapshots separadamente.
3. Materializar os snapshots autorizados no root A03, nos caminhos relativos
   enumerados, preservando bytes e recusando colisões. Resolver cada anexo pela
   referência e digest esperados; o nome do ficheiro isolado não basta, sobretudo
   quando várias avaliações usam nomes iguais. Este passo é da integração
   nativa/operador, não de um serviço de cópia novo. Não anexar diretórios completos.
4. Resolver `trusted_delivery()` por contexto confiado, vinculando a mensagem exata
   ao SHA-256 do recibo, A06 emissor, principal A03, binding e roots. Se não existir
   prova confiável de emissão/autorização, parar para reconciliação; não aceitar
   um recibo só por ter hashes corretos.
5. Usar um root canónico autorizado, sem aliases/symlinks (os controlos
   existentes continuam a rejeitá-los). Criar `Received(a03_root, current_registry, a03_principal, target_root_id,
   trusted_delivery)` e chamar `.complete(analyze)`. Uma chamada semântica recebe
   instruções, dados, referências resolvidas, distinção de confiança e esquema de
   análise integral. Só devolver `analysis`. Verificar perfil e digest no root A03.
6. Guardar a referência confiada, snapshots e handoff para recuperação. Num processo
   novo, repetir os mesmos inputs com callback que falha se invocado: a publicação
   existente é validada e devolvida. Reautorizar e rever digests em cada recuperação.
   Publicação ausente após falha não é prova de conclusão: reconciliar manualmente
   antes de novo turno semântico. Não alegar exactly-once nem recuperação OpenBot
   automática. Guardar cópias autorizadas duráveis antes da limpeza de mensagens.

## Outras transições: revisão, sem expansão de implementação

| Transição | Achado e padrão recomendado |
|---|---|
| A01→A02 | `knowledge`/`publication` resolvem evidência e publicam sob um root. Native delivery não prova acesso às dependências; projetar bruto/evidência autorizados e conservar custódia original. |
| A02→A06 | `Diagnostic.context`/multi-unit dependem de conhecimento e currículo transitivos no root local. Handoff deve enumerar dependências autorizadas; validação semântica continua com A02 e avaliação com A06. |
| A06→A03 histórico | Não abre keys, mas um root ainda reúne dependências e publicação. Aplicar futuramente o mesmo padrão de custódia, sem alterar históricos nesta ação. |
| A03→A04 | `plan`/`adaptive` recuperam perfis e predecessores num root. Separar atestação do produtor da validação complementar antes de adaptar contratos. |
| A04→A05 / A05→A03,A06 | `Session` e análise longitudinal recuperam plano, sessão e cadeias anteriores num root. Projetar só evidência autorizada para o consumidor, mantendo publicação própria. Sem implementação A04/A05 adicional. |
| A00 | `coordinator` reconcilia referências/checkpoints e depende de acesso local. Referência relativa necessita contexto de custódia; recebimento não comprova conclusão nem acesso transitivo. |

O operador associa também a Action 108 ao problema recorrente de root único no
pedido desta ação. Isto é contexto reportado, sem novos logs. O registo histórico
[A109](A109-EVIDENCE-DRIVEN-ASSESSMENT.md#action-108--evidência-runtime-parcial)
documenta uma paragem por insuficiência semântica; não o alterar nem inferir dali
uma reprodução de falha de acesso. A evidência de dependências transitivas na
Action 105 permanece em [A106](A106-PROSPECTIVE-ASSESSMENT.md#evidência-e-política).
Nenhum destes relatos valida a transferência gerida desta solução.

## Action 115 — evidência runtime parcial reportada

Segundo o operador nesta atribuição, Action 115 parou porque `prospective.complete`
acoplava análise/publicação A03 ao Diagnostic/root A06. Não foram fornecidos logs,
versão do runtime, ficheiros ou timestamps que permitam auditoria independente.
Não há evidência de conclusão/publicação A03 nem aceitação fechada. Este relato
justifica a correção, mas não prova entrega, confidencialidade ou recuperação.

## Verificação e limites

Regressões sintéticas cobrem roots/principais separados, proibição explícita de
leitura A06/keys em A03, preservação da origem, alterações e ausência de evidência,
autorização/trust inválidos, revogação e recuperação por intérprete novo.
A suite completa offline é executada por diretório de testes, incluindo research,
sem subscrição/API paga. Resultados finais registados no changelog desta ação.

Limites: autenticação e autorização contextual da entrega são precondições externas;
não há enforcement de confidencialidade em runtime, garantia de verdade semântica,
assinatura criptográfica ou prova independente do freeze temporal. Testes locais de
snapshot não validam a transferência OpenBot instalada. A lista é limitada, não um
framework multi-root; colisões e excesso de limites exigem reconciliação explícita.

Resultado final: **331 testes distintos aprovados** — assessment 45, contracts 47,
curriculum 11, extraction 82, identity 10, learner_profile 54, learning_plan 43,
orchestration 10, review 10 e tutoring 19. Learner_profile foi executado por módulo
em processos isolados: profile 13, longitudinal 18, prospective_analysis 17 e custody
6. A execução final de custody substitui a tentativa preliminar interrompida após
correção da normalização de referências enriquecidas; não se contam tentativas
preliminares como testes adicionais. Os novos testes também corrigiram o uso de
TemporaryDirectory para o root canónico no macOS e a compatibilidade CPython 3.9.
Os **29 schemas** passaram `Draft202012Validator.check_schema`; `pip check` e
`git diff --check` passaram. O guia histórico 0.3.0 arquivado coincide byte a byte
com a baseline. Nenhum ensaio OpenBot foi executado.
