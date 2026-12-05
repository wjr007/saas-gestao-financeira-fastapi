# Banco de dados

## Visão geral

- **ORM:** SQLAlchemy 2.x.
- **Padrão (dev/teste):** SQLite, arquivo `./app.db` na raiz do projeto.
- **Produção:** PostgreSQL, via variável de ambiente `DATABASE_URL`.
- **Migrations:** Alembic, em `alembic/` (migration inicial `0001`).
- **Código da base:** `src/infrastructure/database/` — `base.py`
  (declarative base), `models.py` (tabelas), `session.py` (engine,
  sessão, `get_db`, `init_db`).

## Como conectar

Toda a conexão passa por **uma** variável de ambiente:

```bash
DATABASE_URL=sqlite:///./app.db          # padrão, desenvolvimento
DATABASE_URL=postgresql+psycopg2://usuario:senha@localhost:5432/financeiro   # produção
```

> Nunca commite credenciais. Em produção, `DATABASE_URL` vem do
> ambiente (secret do deploy, `.env` local não versionado, etc.).

### Regras de configuração (RNF-09)

- `src/config.py` centraliza a leitura de variáveis de ambiente
  (`DATABASE_URL`, `ENV`, `LOG_LEVEL`, `CORS_ORIGINS`).
- O engine é criado uma vez em `src/infrastructure/database/session.py`.
- Cada request HTTP recebe **uma sessão própria** via dependência
  `get_db` do FastAPI (`src/interface/api/dependencies.py`): a sessão
  é aberta no início do request e fechada no fim, mesmo em caso de erro.
- Os casos de uso fazem `commit` após uma operação bem-sucedida e
  `rollback` quando uma regra de negócio falha — por isso a criação de
  pedido é atômica (RF-06): se um item não tem estoque, nada é gravado.

## Tabelas

O DER completo — diagrama Mermaid, atributos com tipos e chaves,
relacionamentos com cardinalidades e onde cada restrição é garantida —
está em [`specs/06-der.md`](../specs/06-der.md). Resumo:

| Tabela | Colunas principais |
|---|---|
| `products` | `id` (PK, UUID texto), `name`, `description`, `price_cents`, `stock`, `active`, `created_at` |
| `orders` | `id` (PK), `status`, `created_at` |
| `order_items` | `id` (PK), `order_id` (FK → `orders`), `product_id` (UUID texto), `quantity`, `unit_price_cents` |
| `payments` | `id` (PK), `order_id` (FK → `orders`), `amount_cents`, `method`, `status`, `created_at` |

Relacionamentos (detalhes no DER): `orders` 1:N `order_items`,
`orders` 1:N `payments`, `products` 1:N `order_items` (referência
lógica, **sem FK** — a existência do produto é verificada no caso de
uso, RN-03).

O `total_cents` do pedido **não** é coluna: é derivado da soma dos
itens (`quantity × unit_price_cents`), conforme a spec
(`specs/03-modelo-dominio.md`, RN-02).

## Migrations (Alembic)

```bash
# Aplicar todas as migrations (cria as tabelas)
alembic upgrade head

# Ver o estado atual
alembic current

# Criar uma nova migration após mudar os models
alembic revision --autogenerate -m "descricao da mudança"

# Voltar uma migration
alembic downgrade -1
```

A migration inicial é `alembic/versions/0001_initial.py` e cria as 4
tabelas acima (RNF-10). Em desenvolvimento, a API também cria as
tabelas automaticamente na inicialização (`init_db()`), para rodar sem
Alembic — em produção, use `alembic upgrade head` (ver `docs/pipeline.md`).

## Como rodar local

```bash
# 1. SQLite (padrão, sem nada a configurar)
uvicorn src.main:app --reload

# 2. Com Postgres local (ex.: docker)
# docker run -d --name pg -e POSTGRES_PASSWORD=senha -e POSTGRES_DB=financeiro -p 5432:5432 postgres:16
DATABASE_URL=postgresql+psycopg2://postgres:senha@localhost:5432/financeiro alembic upgrade head
DATABASE_URL=postgresql+psycopg2://postgres:senha@localhost:5432/financeiro uvicorn src.main:app --reload
```

## Healthcheck do banco (RF-13)

`GET /db` executa `SELECT 1` e retorna:

```json
{ "status": "ok", "database": "sqlite" }
```

Se a conexão falhar, retorna `503` com `code: DB_UNAVAILABLE`. O campo
`database` informa só o dialeto — nunca URL, host ou credenciais.

## Testes

Os testes usam um banco SQLite **temporário por teste** (ver
`tests/conftest.py`): nunca tocam no `app.db` de desenvolvimento.
`tests/test_database.py` prova que `alembic upgrade head` cria as 4
tabelas em um banco vazio.
