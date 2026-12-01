# Atlas Knowledge (ALAS)

Sistema multiagente de aprendizagem adaptativa. Primeiro caso de uso: preparação para a certificação Microsoft AI-901.

Baseline funcional v1.0 aprovada; baseline de implementação v0.1.0 em preparação. OpenBot 0.81.3 como runtime observado. O FIX-002 (discover-sources v0.2.0, Research Contract v1.1.0) tem implementação e aceitação no escopo concluídas. A publicação da release continua pendente.

## Documentação
- [Roadmap](docs/ROADMAP.md)
- [Constitution](docs/CONSTITUTION.md)
- [Requisitos](docs/REQUIREMENTS.md)
- [Decisões funcionais](docs/DECISIONS.md)
- [Papéis e responsabilidades](docs/AGENTS.md)
- [Critérios de aceitação](docs/ACCEPTANCE.md)
- [Aceitação da release FIX-002](docs/FIX-002-RELEASE-ACCEPTANCE.md)
- [Dívida técnica](docs/TECHNICAL-DEBT.md)
- [Propostas arquiteturais](docs/adr/README.md)

## Estrutura
`agents/` contém definições versionáveis. `tests/` contém cenários e evidências sanitizadas. `contracts/`, `workflows/` e `scripts/` serão preenchidos incrementalmente.

A configuração do agente e da Skill deve ser exportada da instalação real. Não há deployment automatizado implementado. Não versionar credenciais, memórias, conversas, catálogos reais, avaliações pessoais nem arquivos internos de runtime.
