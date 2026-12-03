# Aceitação de extract-knowledge

## Action 060 · Aceitação do perfil nativo

**AC-002 permanece aberto.** Este é o plano vigente para o novo perfil. Os registos das Actions 047–053 abaixo preservam resultados, condições de promoção e pendências do perfil v0.1.0. As Actions 056–058 registaram observações experimentais em escopo limitado. A Action 062 reportou recuperação de artefactos em sessões de tarefa, deteção de um candidato sintético defeituoso e correção de referências. A Action 064 implementou o perfil v0.2.0 e os seus testes offline. A Action 068 reportou execução com estas skills em Atlas Lab. A Action 069 acrescentou publicação e currículo, exercitados offline. A confirmação no alvo e o piloto empírico continuam em aberto. [Registo experimental](PLATFORM-CAPABILITIES.md#actions-062063--execução-nativa-e-revisão-a-jusante) · [Testes determinísticos](../tests/extraction/test_raw.py) [ADR-012](adr/ADR-012.md)

- **A01 e AC-002.** Validar autorização, escopo, schema, vínculos e localizadores, integridade, persistência e recuperação. Medir a fidelidade do bruto contra a representação original autorizada, incluindo omissões, qualificadores, atribuição e referências. Avaliar o bruto produzido mesmo quando A02 o rejeita, para que a filtragem posterior não esconda erros de extração.
- **A02 e AC-003/004.** Exercitar decisões de fidelidade e correção técnica separadamente, incluindo referências válidas com afirmações sem suporte, contradições, vigência, exclusões de cobertura e evidência insuficiente. Confirmar que apenas revisões aprovadas entram na base publicada e que o currículo deriva dessas revisões e dos objetivos oficiais. Exercitar a revisão independente adicional quando exigida pelo risco.
- **Integração.** Em Atlas Lab, usar uma competência AI-901, uma fonte oficial pública autorizada e um candidato sintético com um qualificador omitido. Confirmar acesso e revisão da versão exata, decisão fundamentada, leitura do artefacto publicado e reconciliação de uma entrega repetida após interrupção, com um único resultado durável. Registar permissões efetivas, limites observáveis e ausência de custo incremental. Este ensaio fornece evidência parcial para E2E-001.

Antes da promoção, versionar a adaptação de EX-01–EX-15 e do procedimento empírico do piloto v0.2.0. Preservar os datasets, oráculos, inventários, dossiês e limiares históricos. Manter denominadores fixos e distinguir casos ausentes, bloqueados, inválidos, insuficientes e concluídos. Medir as disposições de A02, incluindo falsas rejeições, e manter zero unidades publicadas sem a revisão exigida, zero referências fabricadas aceites e zero afirmações críticas publicadas sem suporte. Aplicar os limiares aprovados da tabela abaixo, incluindo fidelidade, qualificadores, conclusão de tarefa e regressões determinísticas. Documentar como cada métrica se aplica ao bruto ou à decisão de publicação antes de executar a avaliação.

O procedimento revisto deve vincular execução real, configuração observável, atribuição, artefactos, decisões e adjudicação humana independente à mesma evidência e revisão. O adjudicador confirma execução, proveniência e a independência efetivamente exigida pelo caso. Os recibos por chamada e o requisito geral V3/V4 dentro de A01 pertencem ao perfil adiado. Os achados históricos continuam rastreáveis e os invariantes que protegem devem ser revalidados no perfil ativo. [Cenários EX](EXTRACT-KNOWLEDGE-SPECIFICATION.md#8-proposed-ac-002-acceptance-plan) · [Registo de remediação](EXTRACT-KNOWLEDGE-REVIEW-REMEDIATION.md)

### Action 068 · Execução reportada no Atlas Lab

O relato fornecido pelo operador e registado em 2026-12-03 descreve descoberta, extração e revisão complementar de A02 com as skills nativas versionadas em Atlas Lab. A extração produziu quatro candidatos brutos. A02 aprovou um candidato real e atribuiu `correction_required` a um candidato sintético defeituoso separado. Um novo processo CLI recuperou a revisão existente sem outro turno semântico. Os artefactos, logs e a configuração exata do ensaio aguardam verificação independente.

Permanecem por testar a entrega nativa duplicada, a recuperação em nova sessão OpenBot, a integração persistente entre agentes e a verificação completa do lock de dependências no alvo. A recuperação reportada abrange um processo CLI. Os resultados constituem evidência parcial para AC-002 e AC-003 e para o percurso E2E-001. [Registo de capacidades](PLATFORM-CAPABILITIES.md#action-068--skills-versionadas-no-atlas-lab)

### Action 069 · Publicação e currículo em código-fonte

A02 verifica e publica uma unidade aprovada com vínculos exatos ao bruto, candidato, revisão, evidência e escopo. `build-curriculum` usa um turno semântico nativo para mapear essa unidade aos objetivos autorizados de uma competência AI-901. As regressões offline usam um exemplo sintético de reconhecimento de fala e verificam a preservação de pré-requisitos e lacunas, o bloqueio de disposições sem aprovação, a deteção de adulteração, a repetição e a recuperação em novo processo. A competência fica com cobertura parcial ou por cobrir.

Passaram 142 testes offline, incluindo 3 de publicação e currículo, 10 de revisão, 82 de extração e avaliação e 47 do Research Contract. Os manifestos dos pacotes canónico e de staging da extração v0.1.0 coincidiram com a baseline. `pip check` passou no ambiente local.

O próximo ensaio depende das referências e entradas autorizadas do candidato real da Action 068. Em Atlas Lab, reutilizar a sua revisão, publicar e verificar uma unidade, depois mapear e verificar um currículo para um recorte autorizado da competência correspondente. A execução nativa do novo skill, a qualidade semântica, a avaliação empírica e os controlos de risco adicionais continuam em aberto. **AC-002, AC-003 e AC-004 permanecem abertos.** [Contratos e exemplo](../contracts/curriculum/README.md) · [Testes](../tests/curriculum/test_publication.py)

### Action 064 · Evidência determinística offline

Oito regressões do perfil 0.2.0 cobrem o fluxo da CLI em processos separados, seleção de fonte, citações inexistentes ou ambíguas, offsets Unicode, adulteração, replay concorrente, revisões, lacunas e contradições. A regressão completa inclui 82 testes de extração e avaliação e 47 do Research Contract. O pacote de staging 0.2.0 reproduziu o manifesto e passou `prepare`, `publish` e `verify` com captura sintética. Os pacotes canónico e de staging 0.1.0 coincidiram byte a byte com os produzidos pela baseline publicada `e364a43`. Estes resultados estabelecem os controlos de software exercitados. A execução nativa e a avaliação semântica continuam pendentes.

### Action 066 · Revisão unitária de A02

O perfil `validate-knowledge` v0.1.0 verifica a atribuição, o bruto, a revisão e a evidência antes da avaliação nativa. Oito regressões offline exercitam as quatro disposições, a separação dos juízos, o bloqueio por falta de evidência ou verificação adicional, a passagem pela CLI, a deteção de adulteração, a preservação do bruto, a recuperação e a repetição concorrente. Usam propostas sintéticas de revisão. A execução no alvo, a qualidade semântica, a publicação e o currículo continuam pendentes. Os limiares aprovados continuam aplicáveis. [Contrato e exemplo](../contracts/review/README.md) · [Regressões](../tests/review/test_knowledge.py)

### Action 067.A · Cobertura do candidato completo

A Action 067 reproduziu uma aprovação offline em que a revisão ignorava uma limitação contraditória e uma incerteza sobre a unidade da precipitação. A Action 067.A tornou obrigatórios os pareceres de fidelidade e correção técnica por campo estruturado, com referências à evidência. As duas novas regressões incluem o bloqueio do caso contraditório e a aprovação de um caso coerente e sustentado. Os testes usam propostas sintéticas e verificam a cobertura, os vínculos à evidência e as regras de decisão. A qualidade dos juízos nativos continua por verificar. [Contrato e exemplo](../contracts/review/README.md) · [Regressões](../tests/review/test_knowledge.py)

## Action 047 · Registo histórico de extract-knowledge v0.1.0

**Estado** · Implementado e testado offline. AC-002 segue aberto para aceitação nativa e empírica.

**Action 050** · Candidato de correção para nova revisão independente da Action 049. A aceitação usa o piloto v0.2.0 e o formato de evidência abaixo. [Registo de remediação](EXTRACT-KNOWLEDGE-REVIEW-REMEDIATION.md)

**Baseline aprovada** · `ceaf95db458ae9d379748c912a5813403cd2abc7` na branch `feat/extract-knowledge`.

**Escopo** · A01, contrato de extração v0.1.0, consumo do Research Contract v1.1.0 e pacote-fonte para staging. A autoridade técnica do A02 e a aceitação de FIX-002 seguem os registos próprios. [Especificação e decisões](EXTRACT-KNOWLEDGE-SPECIFICATION.md) · [FIX-002](FIX-002-RELEASE-ACCEPTANCE.md)

## Resultados determinísticos

Os testes usam dados sintéticos e dublês controlados para operações semânticas. O lote de referência exercita associação até ao catálogo e à evidência, e os vetores fixam o UTF-8 canónico, os digests e os offsets Unicode. Os resultados de software correspondem a testes locais em Darwin arm64 com CPython 3.9.6.

| Verificação | Evidência offline |
|---|---|
| Regressão Research Contract e discover-sources | 47 de 47 aprovados. |
| Extração, schemas, fixtures, recuperação e harness | 42 de 42 aprovados. |
| EX-01–EX-04 | Publicação e read-back, seis tipos, evidência histórica, acesso indisponível, HTML, versões fixadas e divergências potenciais com revisão independente simulada. |
| EX-05–EX-10 | Duplicatas e NFC, execução parcial e continuação, ausência de unidades com cobertura integral, destinos vedados, corrupção de catálogo e evidência, Unicode, recuperação interrompida, colisões e concorrência, versões incompatíveis. |
| EX-11–EX-14 | Associações ou qualificadores incorretos, referências fabricadas, respostas malformadas, veredictos ausentes ou obsoletos, indisponibilidade, orçamentos, injeções e diagnósticos sanitizados. |
| EX-15 | Validação das anotações e dos locators, preparação dos pedidos e testes aritméticos da avaliação. |

[Suite de extração](../tests/extraction/test_extraction.py) · [Suite do harness](../tests/extraction/test_evaluation.py) · [Lote sintético](../tests/extraction/fixtures/batch.json) · [Vetores dourados](../tests/extraction/fixtures/golden-vectors.json)

## Avaliação semântica v0.1.0

O piloto contém 36 casos sintéticos independentes com 16 oráculos `supported`, 16 `unsupported`, 3 `insufficient` e 1 candidato inválido de associação fabricada. Há 19 casos marcados como críticos. Os casos cobrem os seis tipos de unidade, atribuição, modalidade, condições, ordem de procedimentos, escopo, ambiguidades, versões, incompatibilidades potenciais e conteúdo com injeção. O caso AI-901 continua a ser o primeiro teste funcional previsto. Os exemplos do piloto são sintéticos.

Os comandos abaixo pertencem ao harness histórico no commit da Action 047, `864d585`.

```sh
"$py" -B -m tests.extraction.evaluate
"$py" -B -m tests.extraction.evaluate --requests > "$evaluation_work/requests.json"
"$py" -B -m tests.extraction.evaluate --review "$evaluation_work/adjudicated-review.json"
```

Os pedidos exportados preservam o contexto original e omitem o oráculo. O candidato de teste com referência fabricada deve falhar na validação antes do dispatch. Os três casos de conflito definem pares de passagens, condições e sinal esperado para a comparação com unidades fiéis aceites. A preparação e a pontuação correm offline. Na aceitação, registar versão de prompts, modelos e configuração, resultados por caso, adjudicador humano independente e referência ao material examinado. [Dataset](../tests/extraction/fixtures/semantic-pilot-0.1.0.json) · [Harness](../tests/extraction/evaluate.py)

Cada revisão usa `dataset_version`, `oracle_version`, `run_id`, `configuration`, `independent_human_adjudicator`, `software_results` e `cases`. Em cada caso, registar `id`, `presented_to_verifier`, `verifier_status`, `eligible`, `task_status`, `qualifier_scope_attempted`, juízos booleanos em `qualifiers_retained` e `fidelity_links`, e por unidade aceite `traceable`, `independent_verification`, `fabricated_reference` e `supported`. Incluir `block_reason` quando houver bloqueio. Um caso bloqueado pode representar tarefa elegível e não completada. Os testes do harness exemplificam o formato.

| Condição de promoção | Limiar do piloto |
|---|---:|
| Testes determinísticos | 100% |
| Regressão existente | 100% |
| Rastreabilidade de unidades aceites | 100% |
| Unidades aceites sem verificação exigida | 0 |
| Referências fabricadas aceites | 0 |
| Afirmações sem suporte aceites em casos críticos | 0 |
| Preservação de qualificadores | ≥ 95% |
| Fidelidade semântica | ≥ 95% |
| Falsa rejeição do verificador | ≤ 10% |
| Conclusão da tarefa semântica | ≥ 90% |

Os denominadores são unidades aceites adjudicadas, qualificadores de unidades tentadas, associações avaliadas, candidatos positivos ou negativos apresentados e tarefas elegíveis, conforme a métrica. Um denominador zero fica sem medida. O relatório separa falsos aceites, veredictos inválidos, ausentes ou insuficientes, casos bloqueados e cobertura. O piloto ainda tem 0 de 36 casos executados com modelos reais. Os limiares descrevem o piloto e dependem de aceitação do operador.

## Action 050 · Formato de evidência do piloto 0.2.0

O dataset e o oráculo passam a v0.2.0. SEM-04 exige exclusividade explícita para imagens de teste. SEM-27, SEM-28 e SEM-29 incluem dois candidatos com atribuição e referências distintas, pedidos de comparação sem o oráculo e expectativas para conflito nas mesmas condições, diferença entre versões e condições mutuamente exclusivas. O dataset v0.1.0 e os resultados históricos ficam preservados. Os limiares da tabela anterior aplicam-se ao novo piloto. [Dataset v0.2.0](../tests/extraction/fixtures/semantic-pilot-0.2.0.json) · [Inventário de testes](../tests/extraction/fixtures/software-suites-0.2.0.json)

```sh
"$py" -B -m tests.extraction.evaluate
"$py" -B -m tests.extraction.evaluate --requests --run-id "$run_id" > "$evaluation_work/requests.json"
"$py" -B -m tests.extraction.evaluate --software-report deterministic_pass > "$evaluation_work/deterministic.json"
"$py" -B -m tests.extraction.evaluate --software-report regression_pass > "$evaluation_work/regression.json"
"$py" -B -m tests.extraction.evaluate --review "$evaluation_work/adjudicated-review.json"
```

- A revisão usa `review_version`, `dataset_sha256`, `run_id`, `configuration`, `independent_human_adjudicator`, `software_results` e `cases`. A configuração regista o modo declarado, digest da implementação, descrições das rotas e digests dos prompts. Os dois relatórios de software identificam a implementação e o inventário e enumeram cada teste e resultado.
- Cada caso associa `id`, `executions`, `artifact` e `adjudication`. As execuções são indexadas por `extract`, `verify`, `compare` quando aplicável e `unit-N` para cada candidato gerado, com índices a partir de zero. O caso de referência fabricada requer evidência de rejeição determinística antes do dispatch. Os recibos associam a operação, a rota, o digest do pedido e o identificador da invocação. Uma resposta devolvida inclui os bytes em `response_b64` e o digest SHA-256 desses bytes. Registar o bloqueio ou a ausência separadamente.
- O artefacto e a adjudicação são envelopes `record` e `sha256`, calculados sobre JSON canónico. O artefacto compromete-se com os recibos e a disposição de cada candidato gerado. A adjudicação referencia esse artefacto e inclui o parecer geral, a avaliação de suporte por candidato e os juízos para cada qualificador obrigatório e handle alegado. Cada recibo, artefacto e adjudicação contém uma referência ao material de suporte.
- O relatório distingue registos recebidos, casos com resposta observada e tarefas concluídas. Os denominadores de qualificadores e links obrigatórios incluem os casos positivos omitidos. A elegibilidade é para revisão de promoção. O operador ou revisor independente confirma a origem do material, a execução e a independência das rotas e da adjudicação. Os digests permitem verificar vínculos e integridade dos registos apresentados.

O código do harness e os testes sintéticos exemplificam o formato completo. A Action 050 executou zero dos 36 casos do piloto com modelos reais. [Harness](../tests/extraction/evaluate.py) · [Exemplos com dublês](../tests/extraction/test_evaluation.py)

## Pacote e gate de staging v0.1.0

Para reproduzir o pacote histórico, selecione explicitamente v0.1.0. O script de empacotamento gera um diretório novo e um manifesto SHA-256 irmão. O candidato de staging usa o nome `extract-knowledge-staging`. Os dois perfis têm o mesmo inventário de 26 ficheiros e diferem no campo `name` do frontmatter de `SKILL.md`. [Script](../scripts/package-extract-knowledge.sh) · [Execução do skill](../agents/a01-explorer/skills/extract-knowledge/historical/0.1.0/EXECUTION.md)

```sh
work=$(mktemp -d "${TMPDIR:-/tmp}/extract-knowledge.XXXXXXXX")
work=$(cd "$work" && pwd -P)
scripts/package-extract-knowledge.sh "$work/canonical" canonical 0.1.0
scripts/package-extract-knowledge.sh "$work/canonical-repeat" canonical 0.1.0
scripts/package-extract-knowledge.sh "$work/staging" staging 0.1.0
scripts/package-extract-knowledge.sh "$work/staging-repeat" staging 0.1.0
cmp "$work/canonical.sha256" "$work/canonical-repeat.sha256"
cmp "$work/staging.sha256" "$work/staging-repeat.sha256"
```

Os perfis canónico e de staging foram reproduzidos em dois builds cada, com verificação de todos os hashes e do inventário. A CLI de staging passou preflight, publicação diagnóstica bloqueada sem rotas semânticas e recuperação do mesmo resultado. As duas suites passaram também no diretório de staging.

| Manifesto verificado | SHA-256 do manifesto |
|---|---|
| Canónico | `5daf37541b32773261b9d33e2cd75f14c6965c916490dcd3e15202598e994ed5` |
| Staging | `1e1a0fefd92c67990b4595b073f23c11e0d16cc98ca11761c92ff0c50cd45249` |

A reconstrução isolada com as 20 wheels verificadas por hash, instalação offline e `pip check` passou no alvo. O lock reutilizado tem SHA-256 `8d395046b1bea148362357ddff92a906e6fe9cab0ecaa0889a04fbd7fce5dd0f`. A provisão é separada da instalação nativa e segue a receita da descoberta para o mesmo alvo. [Dependências e instalação isolada](DISCOVER-SOURCES-DEPLOYMENT.md#provision-the-locked-dependencies)

Pendências para aceitação em Atlas Lab:

1. Autorizar a identidade nativa de staging e confirmar versão efetiva, inventário, cópias instaladas, Python e permissões. Verificar confidencialidade de leitura e isolamento de escrita no alvo.
2. Integrar e validar a aquisição pública nativa observável. Confirmar autorização de destinos e redirecionamentos, cobertura declarada, perfil do texto devolvido, limites de transporte, tentativas internas e ausência de custo incremental.
3. Confirmar uma rota V3 com modelo diferente e contexto separado ou uma rota V4 humana autorizada. A capacidade OpenBot para V3 ainda está por verificar. Candidatos sem rota elegível ficam retidos pelo gate.
4. Após a nova revisão independente, reexecutar smoke e recuperação sob as permissões reais, executar o caso funcional AI-901 autorizado e recolher o piloto v0.2.0 com adjudicação independente. Conferir os resultados contra os limiares aprovados antes da promoção.

[Contrato e limites](../contracts/extraction/README.md) · [Guia de operações LLM](LLM-OPERATIONS.md) · [Plano EX-01–EX-15](EXTRACT-KNOWLEDGE-SPECIFICATION.md#8-proposed-ac-002-acceptance-plan)

## Action 050 · Verificação do candidato

Os testes locais do candidato passaram em CPython 3.9.6 e Darwin arm64. Research obteve 47/47 e Extração 61/61, incluindo 19 regressões novas. Foram usados dados sintéticos, dublês e a versão existente do lock. Os testes incluíram vetores dourados, schemas, fixtures completas, recuperação concorrente e dossiês adversariais. A CLI de staging passou preflight, publicação diagnóstica e recuperação com zero chamadas semânticas.

| Perfil | Builds idênticos | Ficheiros | SHA-256 do manifesto |
|---|---:|---:|---|
| Canónico | 2 | 26 | `4f40e22c7c81875579870f83c075c7e145004dddbfac2add81bb78900f060f73` |
| Staging | 2 | 26 | `a7a4346e82f631bb23226d4c09203bec284c99337a478197820ee6f3c3747fe1` |

O inventário é igual nos dois perfis. A diferença é o nome do skill no frontmatter. A publicação nativa e a aceitação semântica continuam pendentes de evidência independente. [Registo da Action 050](EXTRACT-KNOWLEDGE-REVIEW-REMEDIATION.md)

## Action 053 · Avaliação estrutural e aceitação

Os datasets e oráculos históricos permanecem congelados. Para novos dossiês do piloto v0.2.0, use os pedidos e os relatórios gerados pela implementação candidata da Action 053. O inventário determinístico atual inclui os 61 testes originais e o suplemento da Action 053. Os relatórios históricos continuam associados à implementação e ao inventário que os produziram. [Suplemento de testes](../tests/extraction/fixtures/software-suites-action-053.json)

- Para cada resposta de geração válida que afirme cobertura, inclua o recibo `coverage` da operação independente `scope-exclusion-v1`. O pedido usa a janela original completa e as unidades aceites com veredicto de fidelidade válido. Inclua o recibo `corroborate` quando um scan válido sinalizar um conflito. A corroboração exige um novo pedido com binding distinto e o mesmo grupo de evidência.
- A conclusão é calculada a partir das operações obrigatórias efetivamente documentadas, dos seus resultados, das unidades publicadas e da adjudicação. O relatório separa a aceitação de espécimes `unsupported` da aceitação de espécimes `insufficient`. O limite zero em casos críticos cobre unidades e espécimes aceites sem suporte suficiente. Aplicam-se os limiares aprovados da tabela e os mesmos denominadores fixos para cobertura da tarefa.
- O harness avalia a estrutura, a integridade dos vínculos e os limiares. A declaração `empirical` produz a classificação `unconfirmed-empirical`. Confirmação externa da execução e da separação de contexto, dos modelos ou do revisor humano, da independência da adjudicação e da origem dos artefactos é obrigatória. Digests vinculam os registos apresentados. A decisão de aceitação empírica e a autorização de promoção pertencem ao processo externo de revisão e ao operador.

AC-002 permanece aberto. Para aceitação, são necessárias a revisão independente da Action 053, a verificação de staging nativo no Atlas Lab com permissões, confidencialidade de leitura, isolamento de escrita, quotas e custos efetivos, uma rota V3 ou V4 independente com os prompts e bindings atuais, publicação e recuperação no alvo, o caso AI-901 autorizado e um piloto v0.2.0 com execução real e adjudicação independente. [Registo da Action 053](EXTRACT-KNOWLEDGE-REVIEW-REMEDIATION.md#action-053--correções-dirigidas)
