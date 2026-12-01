# Action 047 · extract-knowledge v0.1.0

**Estado** · Implementado e testado offline. AC-002 segue aberto para aceitação nativa e empírica.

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

Executar a partir do repositório, com as dependências do contrato:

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

## Pacote e gate de staging

O script de empacotamento gera um diretório novo e um manifesto SHA-256 irmão. O candidato de staging usa o nome `extract-knowledge-staging`. Os dois perfis têm o mesmo inventário de 26 ficheiros e diferem no campo `name` do frontmatter de `SKILL.md`. [Script](../scripts/package-extract-knowledge.sh) · [Execução do skill](../agents/a01-explorer/skills/extract-knowledge/EXECUTION.md)

```sh
work=$(mktemp -d "${TMPDIR:-/tmp}/extract-knowledge.XXXXXXXX")
work=$(cd "$work" && pwd -P)
scripts/package-extract-knowledge.sh "$work/canonical"
scripts/package-extract-knowledge.sh "$work/canonical-repeat"
scripts/package-extract-knowledge.sh "$work/staging" staging
scripts/package-extract-knowledge.sh "$work/staging-repeat" staging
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
4. Reexecutar smoke e recuperação sob as permissões reais, executar o caso funcional AI-901 autorizado e recolher os resultados semânticos adjudicados. Rever os limiares e a cobertura com o operador antes da promoção.

[Contrato e limites](../contracts/extraction/README.md) · [Guia de operações LLM](LLM-OPERATIONS.md) · [Plano EX-01–EX-15](EXTRACT-KNOWLEDGE-SPECIFICATION.md#8-proposed-ac-002-acceptance-plan)
