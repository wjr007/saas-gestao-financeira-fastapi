# Tarefas executadas

Lista viva das tarefas do projeto, cada uma ligada aos requisitos da
spec (`specs/02-requisitos.md`). Status: ✅ feito · 🔄 em andamento ·
⏳ pendente. Atualizar esta lista a cada mudança — ela é o registro de
execução do SDD.

## Tarefas concluídas

| # | Tarefa | Requisitos | Status |
|---|---|---|---|
| T01 | Escrever a especificação em `specs/` (visão, requisitos, domínio, API, testes) | base de tudo (SDD) | ✅ feito |
| T02 | Criar repositório público `saas-gestao-financeira-fastapi` no GitHub (`wjr007`) | — | ⏳ bloqueado — ver nota abaixo |
| T03 | Implementar domínio: entidades `Product`, `Order`, `OrderItem`, `Payment`, enums, invariantes e erros | RF-01–RF-11, INV-01–INV-05 | ✅ feito |
| T04 | Implementar interfaces de repositório no domínio | RNF-01, RNF-02 | ✅ feito |
| T05 | Implementar casos de uso: produtos, pedidos, pagamentos | RF-01–RF-11 | ✅ feito |
| T06 | Implementar base de conexão com o banco em `src/infrastructure/database/` (SQLAlchemy, sessão por request, `DATABASE_URL`, SQLite padrão, Postgres pronto) | RNF-09, RF-13 | ✅ feito |
| T07 | Criar migration inicial com Alembic (`0001`: `products`, `orders`, `order_items`, `payments`) | RNF-10 | ✅ feito |
| T08 | Implementar repositórios SQLAlchemy | RNF-02, RNF-03 | ✅ feito |
| T09 | Implementar camada HTTP (`src/interface/`): rotas, schemas Pydantic, dependências, tratamento de erros padronizado | RF-01–RF-13, RNF-04, RNF-05 | ✅ feito |
| T10 | Implementar healthchecks `GET /health` e `GET /db` | RF-12, RF-13 | ✅ feito |
| T11 | Configurar backend base: `src/config.py` (env), logs por request, CORS configurável | RNF-11 | ✅ feito |
| T12 | Escrever testes pytest (domínio, casos de uso com fakes, API, arquitetura, banco) | RNF-07, `specs/05-testes.md` | ✅ feito |
| T13 | Configurar CI no GitHub Actions (lint + testes) | RNF-08, `docs/pipeline.md` | ✅ feito |
| T14 | Escrever documentação: `docs/arquitetura.md`, `docs/banco-de-dados.md`, `docs/backend.md`, `docs/regras.md`, `docs/pipeline.md` | RNF-12 | ✅ feito |
| T15 | Escrever README com como rodar, endpoints e arquitetura | RNF-06, RNF-12 | ✅ feito |
| T16 | Verificar localmente: `pytest` passando e API subindo (`/health` e `/db` respondendo) | RNF-07 | ✅ feito |
| T17 | Publicar o projeto no repositório GitHub | — | ⏳ bloqueado — ver nota abaixo |
| T18 | Clarificar a metodologia na spec: RF × RNF (o que o sistema faz × como deve se comportar) e seção "Fora de escopo" (FE-01 a FE-08) em `specs/02-requisitos.md`; corrigir `specs/01-visao-geral.md` (RF-13, RNF-09 a RNF-12, Alembic no escopo) | `specs/02-requisitos.md` §2.3, RNF-12 | ✅ feito |
| T19 | Criar o DER em `specs/06-der.md` (Mermaid `erDiagram`, 4 tabelas, relacionamentos e restrições) e referenciá-lo em `docs/banco-de-dados.md` e `docs/regras.md` | RNF-09, RNF-10, RNF-12 | ✅ feito |
| T20 | Criar o diagrama Mermaid de MVC em `docs/mvc.md`, incluir o mesmo diagrama em `docs/arquitetura.md` e referenciar a partir do README | RNF-01, RNF-12 | ✅ feito |
| T21 | Re-verificar após T18–T20 (só documentação, sem mudança de código): `ruff check src tests` e `pytest` | RNF-07 | ✅ feito |

> **Nota sobre T02/T17 — bloqueio (não é "feito"):** a criação do
> repositório via API do GitHub foi recusada com `403 Resource not
> accessible by integration` — o token do Muse GitHub App não tem
> permissão para criar repositórios. O projeto está pronto localmente
> (50+ arquivos, push preparado) e **falta o Walteir criar o
> repositório público vazio `saas-gestao-financeira-fastapi` em
> `wjr007`** e garantir o acesso do Muse GitHub App a ele; aí o push
> é feito e T02/T17 passam a ✅. Versões anteriores deste arquivo
> marcavam T02/T17 como feitas por engano — corrigido aqui.

## Cobertura de requisitos

| Requisito | Status | Onde está |
|---|---|---|
| RF-01 a RF-03 (catálogo) | ✅ feito | `src/application/use_cases.py`, `src/interface/api/routers.py`, `tests/test_api.py` |
| RF-04 a RF-07 (pedidos) | ✅ feito | `src/application/use_cases.py`, `src/domain/entities.py`, `tests/test_use_cases.py` |
| RF-08 a RF-11 (pagamentos) | ✅ feito | `src/application/use_cases.py`, `src/domain/entities.py`, `tests/test_use_cases.py` |
| RF-12 (`/health`) | ✅ feito | `src/interface/api/routers.py`, `tests/test_api.py` |
| RF-13 (`/db`) | ✅ feito | `src/interface/api/routers.py`, `src/infrastructure/database/session.py`, `tests/test_api.py` |
| RNF-01 (Clean Architecture) | ✅ feito | `tests/test_architecture.py` |
| RNF-02 (persistência trocável) | ✅ feito | `src/domain/repositories.py` + fakes em `tests/` |
| RNF-03 (SQLite padrão) | ✅ feito | `src/config.py`, `src/infrastructure/database/session.py` |
| RNF-04 (validação na borda) | ✅ feito | `src/interface/api/schemas.py` |
| RNF-05 (erros padronizados) | ✅ feito | `src/interface/api/errors.py` |
| RNF-06 (OpenAPI) | ✅ feito | FastAPI automático em `/docs` |
| RNF-07 (testes) | ✅ feito | `tests/`, `pytest` |
| RNF-08 (CI) | ✅ feito | `.github/workflows/ci.yml` |
| RNF-09 (base de conexão) | ✅ feito | `src/infrastructure/database/` |
| RNF-10 (Alembic) | ✅ feito | `alembic/versions/0001_initial.py` |
| RNF-11 (logs/CORS/config) | ✅ feito | `src/config.py`, `src/main.py` |
| RNF-12 (docs vivas) | ✅ feito | `specs/`, `docs/`, este arquivo |
| FE-01 a FE-08 (fora de escopo) | ⛔ não implementar | `specs/02-requisitos.md` §2.3 — intencionalmente fora; viram RF/RNF novos se entrarem no escopo |
| DER (06-der.md) | ✅ feito | `specs/06-der.md`, verificado contra `alembic/versions/0001_initial.py` e `src/infrastructure/database/models.py` |
| MVC (docs/mvc.md) | ✅ feito | `docs/mvc.md`, `docs/arquitetura.md`, README |

## Pendente (próximos passos, fora desta entrega)

| # | Tarefa | Requisitos | Status |
|---|---|---|---|
| P01 | Autenticação (JWT) e multi-tenant | fora de escopo (FE-01, FE-02) | ⏳ pendente |
| P02 | Gateway de pagamento real (Pix/cartão) | fora de escopo (FE-03) | ⏳ pendente |
| P03 | Deploy automatizado (CD) | `docs/pipeline.md` | ⏳ pendente |
| P04 | Lock otimista / controle de concorrência no estoque | fora de escopo (FE-07) | ⏳ pendente |
| P05 | Frontend / interface web | fora de escopo (FE-04) | ⏳ pendente |
| P06 | Criar o repositório vazio no GitHub (passo do Walteir) e fazer o push | T02, T17 | ⏳ bloqueado — aguardando o Walteir |
