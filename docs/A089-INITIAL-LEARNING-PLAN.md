# Action 089 — plano inicial A04

Baseline: 38db1d55e569af35b79b6955c6f9b3c3b966d9f3.
Implementação em código-fonte: identidade A04, skill nativa plan-learning 0.1.0,
contrato/schema independente, fronteira semântica fina, orçamento explícito, publicação
imutável e recuperação com revalidação. Sem execução nativa, deployment, commit,
push, despesas, acesso a Atlas Lab, A05 ou infraestrutura de agendamento.

Evidência runtime reportada pelo utilizador no brief da Action 089, registada em
2026-12-03, não verificada independentemente: Action 088 concluiu o primeiro perfil
nativo A03, preservando o diagnóstico sintético Action 085 (recordação 2/2,
compreensão 1/2, aplicação 0/2, total 3/6). Hipótese provisória de confusão entre
classificação e geração de imagens. Preferências, retenção e eficácia dos métodos
continuam desconhecidas; cobertura curricular parcial. Nenhum artefacto real foi lido.

As regressões são exclusivamente sintéticas. As garantias determinísticas abrangem
schema, referências, titularidade, proveniência, autorização, objetivos cobertos,
limites temporais e persistência. A pertinência semântica e qualidade pedagógica
exigem execução nativa futura. Não se estabelece eficácia causal, domínio ou retenção.
Todos os critérios de aceitação permanecem OPEN, incluindo AC-007 e AC-008.
Próximo passo mínimo: autorizar separadamente um ensaio nativo com descriptor real
Action 088 e orçamento explícito, usando o guia preparado.

Verificação offline concluída em 2026-12-03 com o ambiente `.venv` existente, sem
instalar dependências: `.venv/bin/python -B -m unittest discover -s tests/<suite>
-p 'test_*.py' -q`. Suites: assessment 31, contracts 47, curriculum 11, extraction 82,
identity 10, review 10, learner_profile 13, learning_plan 29: **233 testes aprovados**.
Os 29 testes A04 cobrem contratos/schema independente, autorização e revogação,
reutilização pública, titularidade, integridade e proveniência, vínculos de evidência,
objetivos desconhecidos/não cobertos, referências, orçamento/tempos, separação de
resultados esperados/observados, exclusão estrutural de gabaritos, publicação imutável,
recuperação após confirmação interrompida e handoff. `git diff --check` sem erros.
A tentativa inicial com Python do sistema não tinha jsonschema; foi utilizado o
ambiente virtual já existente. Os dados pedagógicos dos testes são doubles sintéticos,
não um plano nativo para o diagnóstico de imagens nem evidência de qualidade semântica.
