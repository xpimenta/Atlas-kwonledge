# Action 118 — planeamento adaptativo contínuo

Baseline `aa1036e4437677b8ab88471c8072e6886e40c8ba`. Implementação offline,
2026-12-06. Sem execução nativa, deployment, novos serviços ou despesas.
Todos os critérios de aceitação abertos permanecem abertos, incluindo qualidade
semântica, AC-007/008, confidencialidade e validação empírica do ciclo completo.

## Investigação antes da implementação

A [EEF, Teacher Feedback to Improve Pupil Learning](https://educationendowmentfoundation.org.uk/education-evidence/guidance-reports/feedback)
recomenda objetivos de aprendizagem claros, avaliação formativa de lacunas e
feedback que oriente ações futuras. O contexto original é escolar (5–18 anos):
transferência para preparação individual de certificações não foi demonstrada aqui.
[How People Learn II, capítulo 7](https://www.nationalacademies.org/read/24783/chapter/9)
relaciona decisões instrucionais com conhecimento prévio, contexto, feedback e
participação do aprendiz. Não estabelece que qualquer mudança de método seja
necessária, nem permite inferir eficácia a partir de uma observação individual.

Alternativas: repetir planos iniciais perde o predecessor; impor mudança confunde
adaptação com intervenção; um framework de experimentação ou novo armazenamento
acrescentaria complexidade sem evidência. Escolha: versão opt-in pequena sobre
persistência, identidade e custódia existentes, mantendo decisões semânticas em A04
e validação complementar das evidências públicas no consumidor. A documentação e
a evidência nativa delimitada já revistas na [Action 116](A116-CROSS-AGENT-ARTIFACT-CUSTODY.md)
sustentam mensagens/anexos geridos e workspaces próprios. Não se faz nova alegação
sobre a versão instalada nem investigação de plataforma nesta ação.

## Evidência runtime Action 117 — reportada pelo operador

O pedido desta ação reporta recibo A06 0.1.0, cinco lotes nativos de anexos geridos,
integridade de 46 documentos, registry sintético autorizado pelo operador, uma
análise semântica nativa assíncrona, publicação A03 0.4.0 e recuperação em processo
novo sem repetição semântica. Métrica observada **1/1**; avaliabilidade procedimental
**unevaluable**; disposição da hipótese **inconclusive**. Não foram fornecidos
logs/artefactos para auditoria independente nesta ação. Preservam-se limitações de
atestação, independência, cobertura, congelamento temporal, confidencialidade e
validade experimental. Isto não prova eficácia de aprendizagem, causalidade,
retenção, domínio ou isolamento efetivo. Não altera resultados Actions 100/113/115/116.

## Implementação e garantias delimitadas

`contracts.learning_plan.continuous` e learning-plan 0.3.0 aceitam o perfil
prospectivo 0.4.0 e o plano adaptativo exato que esse perfil avaliou, seja 0.2.0 ou
0.3.0. Não procuram um plano inicial nem reinterpretam `/adaptation` como `/draft`.
Schemas históricos permanecem inalterados. Dois parâmetros opcionais de validação
em `prospective.interpret` permitem validação pública contínua; defaults históricos
mantêm comportamento. A03 Received seleciona esses validadores somente para
plano 0.3.0, permitindo publicação/recuperação 0.4.0 no ciclo seguinte. Isto não
ativa o produtor A06 nem executa análise nativa.

A03 emite um recibo específico após recuperar/verificar a sua própria publicação
com callback que falha se análise nova for necessária. A04 recebe apenas snapshots
explicitamente autorizados no seu workspace. Confere remetente/destinatário/roots
por `trusted_delivery`, schemas, digests, allowlist, proveniência A06→A03, perfil,
predecessor, evidência pública de avaliação, aritmética e permissões de reutilização.
Não abre chaves; A06 continua responsável por rubrica, freeze e correção semântica.
Hashes não autenticam remetentes. Autenticação contextual e materialização dos
anexos são precondições nativas/do operador, sem transporte ou identidade novos.

`Received.complete()` prepara pacote com instruções, autoridade, perfil completo,
plano anterior, currículo, referências públicas transitivas e esquema sem `$ref`.
`complete(response)` exige `{packet_sha256, adaptation}` e reconstitui o pacote
atual. Uma resposta obsoleta é recusada. Publicação imutável inclui digest do pacote,
experimento e métrica anteriores intactos; decisões e apontadores são validados,
assim como cobertura curricular, tempo e autoridade. Relevância dos argumentos e
qualidade pedagógica continuam probabilísticas. Não há deteção determinística de
qualquer alegação causal escrita em prosa. O pacote mantém o histórico transitivo
integral, incluindo o próprio recibo A03→A04 necessário ao ciclo seguinte;
atestação não é promovida a prova independente. A lista mantém o limite existente
de 256 documentos e limites de bytes: excedê-los exige reconciliação autorizada,
sem apagar histórico silenciosamente nem prometer ciclos ilimitados.

Maintain/adjust/replace/defer são permitidos conforme autorização atual. Não há
mudança obrigatória. Defer exige intervenção nula. Lacunas de conhecimento e de
avaliação devem ser explícitas em evidence_requirements; conteúdo não coberto não
pode entrar em atividades. Métrica futura é proposta distinta, nunca correção
retrospetiva. Sem estratégia, sessões, avaliações ou despesa automaticamente executadas.

## Procedimento nativo preparado, não executado

1. O operador recupera registry 0.1.0 sintético: IDs de aprendiz/objetivo e owner
   explícitos, grants únicos ativos por principal e operação, `knowledge.reuse`
   quando aplicável. Autoriza escopo, destinatários e decisões/intervenção/minutos
   separadamente. Regista nova revision e conserva snapshots anteriores; não
   reescreve fixture histórica nem infere autorização do texto recebido.
2. A03 chama `continuous.issue(received_a06, profile_handoff, a03_root_id,
   a04_principal, a04_root_id)`. O recibo e documentos enumerados são enviados por
   anexos geridos existentes, em lotes ligados ao mesmo recibo quando necessário.
   Verificar limites instalados; não editar manifests internos. Transferir bytes
   exatos, recusando colisões e sem incluir diretórios ou chaves.
3. Materializar somente esses snapshots no root canónico A04. Resolver
   `trusted_delivery()` pelo contexto nativo autenticado/reconciliação explícita,
   com recibo/digest, binding, principais e roots; nunca pelo JSON recebido.
4. Instanciar `continuous.Received(root, current_registry, principal, root_id,
   trusted_delivery, authority)`. `complete()` devolve publicação recuperada ou
   packet/packet_sha256. Guardar o pacote exato com ferramentas existentes.
5. Só com autorização de execução separada, submeter **uma tarefa nativa
   assíncrona** com esse packet. Manter identificador da tarefa e digest no estado
   operacional existente. Aguardar pela tarefa original; não gerar outra por timeout.
   A tarefa devolve adaptation; o caller associa o digest original e chama
   `complete(response)`. Resposta inválida não desencadeia retry semântico.
6. Verificar publicação/digest e guardar handoff. Em processo novo, usar os mesmos
   inputs e `complete()`; publicação válida é recuperada sem tarefa semântica.
   Revalidar permissões e evidência atual. Falha antes de publicação requer
   reconciliação manual da tarefa/resposta original; não existe exactly-once nem
   recuperação nativa automática demonstrada. Preservar cópias autorizadas antes
   da limpeza de mensagens. Instruções/schema alterados criam pacote distinto.

Uso normal de contas de subscrição já registadas está autorizado sem telemetria
independente nem confirmação financeira repetida. Compras, créditos API e serviços
com cobrança separada exigem autorização. Esta ação não autoriza ensaio nativo.

## Menores compatibilidades restantes

- **A05:** aceitar handoff/plano 0.3.0 e perfil permitido 0.4.0 por custódia exata;
  executar somente intervenção não nula separadamente autorizada e publicar sessão
  com plano/digest exatos, exposição realizada/incompleta e gaps. Parar em defer.
  Sem implementação A05 nesta ação; o tutor 0.1.0 continua incompatível.
- **A06:** admitir plano 0.3.0 em verified_plan e na verificação de proveniência,
  receber projeção autorizada de A04/A05 no seu workspace, congelar nova membership
  antes de respostas e manter geração/correção independentes. Reutilizar assessment
  0.4/0.5 e membership 0.1, sem novo motor de métricas. Nunca entregar hipótese,
  limiar ou expectativas ao turno nativo de classificação.
- **A03:** a receção pública e publicação 0.4.0 já selecionam validação contínua
  para plano 0.3.0. O emissor A06 ainda usa defaults históricos: a compatibilidade
  restante pertence à verificação/publicação custodial de A06, sem coagir versões antigas.
- **A00/operador:** reconciliar entrega/tarefa e autorização atuais; handoff 0.3.0
  bloqueia execução até consumidores compatíveis e autorização própria. Defer não
  autoriza uma avaliação. Nenhum consumidor é invocado por este incremento.

## Verificação offline

**340 testes distintos com resultado final aprovado**: assessment 45, contracts
47, curriculum 11, extraction 82, identity 10, learner_profile 54, learning_plan
52, orchestration 10, review 10 e tutoring 19. Learner_profile foi executado por
módulo em processos isolados: profile 13, longitudinal 18, prospective_analysis 17
e custody 6. Os 31 schemas passaram Draft202012Validator.check_schema; pip check
e git diff --check passaram. Nenhuma dependência foi acrescentada.

Comando base: `.venv/bin/python -B -m unittest discover -s tests/<diretório> -p
'test_*.py' -q`; para learner_profile usar cada nome test_*.py individualmente.
A execução de learning_plan percorreu 52 casos: 43 históricos aprovados e duas
falhas em versões preliminares das regressões novas. Após corrigir a projeção
sintética de dependências e a expectativa de autorização de persistência, a
repetição integral de test_continuous.py aprovou os nove casos em 65,161 s.
A regressão sucessiva também revelou a necessidade real de incluir o próprio
recibo A03→A04 nas referências resolvidas; a correção foi coberta nessa repetição.
Custody foi repetido após a compatibilidade pública A03: seis aprovados. Não se
contam tentativas preliminares ou repetições como testes distintos adicionais.

As regressões cobrem quatro decisões, evidência insuficiente, escopo curricular,
autoridade, workspaces próprios, proveniência/predecessor incorretos, digests,
pacotes obsoletos, ausência de evidência, revogação, histórico imutável, perda de
acknowledgement e recuperação em processo novo sem turno semântico. O caso de
revisões sucessivas usa uma projeção pública A06 sintética para o ciclo seguinte,
publica o novo perfil em A03 e verifica a sua emissão antes da nova publicação A04;
não constitui implementação nem execução do produtor A06 futuro.

Testes sintéticos não fecham aceitação semântica, transferência gerida, isolamento,
confidencialidade, eficácia ou os restantes critérios abertos. Sem ensaio OpenBot.
