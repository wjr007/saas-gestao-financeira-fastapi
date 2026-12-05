# SaaS de Gestão Financeira — FastAPI + Clean Architecture + SDD

API de demonstração para um SaaS de gestão financeira com **catálogo,
pedidos e pagamentos** — o mesmo domínio do projeto prático de System
Design para SaaS com IA da DIO. Criada do zero pelo Muse como agente de
código, seguindo **Spec-Driven Development (SDD)**: a especificação em
[`specs/`](specs/) foi escrita antes do código, e o código a implementa.

## Como rodar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# SQLite por padrão (sem configurar nada)
uvicorn src.main:app --reload

# Documentação interativa: http://localhost:8000/docs
```

Com Postgres:

```bash
DATABASE_URL=postgresql+psycopg2://usuario:senha@localhost:5432/financeiro alembic upgrade head
DATABASE_URL=postgresql+psycopg2://usuario:senha@localhost:5432/financeiro uvicorn src.main:app --reload
```

Variáveis de ambiente: `DATABASE_URL` (padrão `sqlite:///./app.db`),
`ENV`, `LOG_LEVEL`, `CORS_ORIGINS`. Detalhes em
[`docs/banco-de-dados.md`](docs/banco-de-dados.md) e
[`docs/backend.md`](docs/backend.md).

## Arquitetura (Clean Architecture)

```text
        ┌─────────────────────────────────┐
        │  interface (FastAPI, Pydantic)  │  ← HTTP, JSON, validação
        └───────────────┬─────────────────┘
        ┌───────────────┴─────────────────┐
        │  infrastructure (SQLAlchemy,    │  ← banco, config, logs
        │  repositories, database/)       │
        └───────────────┬─────────────────┘
        ┌───────────────┴─────────────────┐
        │  application (casos de uso)     │  ← orquestra domínio + portas
        └───────────────┬─────────────────┘
        ┌───────────────┴─────────────────┐
        │  domain (entidades, regras,     │  ← NÃO depende de ninguém
        │  interfaces de repositório)     │
        └─────────────────────────────────┘
```

Regra de ouro: o domínio não importa FastAPI, SQLAlchemy nem Pydantic
(verificado por `tests/test_architecture.py`). Detalhes em
[`docs/arquitetura.md`](docs/arquitetura.md).

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/health` | Saúde da API |
| `GET` | `/db` | Saúde do banco |
| `POST` | `/products` | Criar produto |
| `GET` | `/products` | Listar produtos |
| `GET` | `/products/{id}` | Consultar produto |
| `POST` | `/orders` | Criar pedido |
| `GET` | `/orders` | Listar pedidos |
| `GET` | `/orders/{id}` | Consultar pedido |
| `POST` | `/orders/{id}/cancel` | Cancelar pedido |
| `POST` | `/orders/{id}/payments` | Criar pagamento |
| `GET` | `/orders/{id}/payments` | Listar pagamentos do pedido |
| `POST` | `/payments/{id}/approve` | Aprovar pagamento |
| `POST` | `/payments/{id}/decline` | Recusar pagamento |
| `POST` | `/payments/{id}/refund` | Estornar pagamento |

Contratos completos em [`specs/04-api.md`](specs/04-api.md). Valores
monetários sempre em **centavos** (`int`).

Exemplo rápido:

```bash
curl -X POST localhost:8000/products \
  -H 'Content-Type: application/json' \
  -d '{"name": "Plano Pro", "price_cents": 4990, "stock": 10}'
```

## Testes

```bash
pip install -r requirements-dev.txt
pytest            # todos os testes
ruff check src tests   # lint
```

Plano de testes e critérios de aceitação em
[`specs/05-testes.md`](specs/05-testes.md).

## Documentação

- [`specs/`](specs/) — especificação (fonte da verdade): visão, requisitos (RF × RNF, fora de escopo), modelo de domínio, contratos de API, plano de testes, DER.
- [`docs/arquitetura.md`](docs/arquitetura.md) — camadas e regras de dependência.
- [`docs/mvc.md`](docs/mvc.md) — diagrama Mermaid de MVC e como ele vive na camada de interface da Clean Architecture.
- [`specs/06-der.md`](specs/06-der.md) — DER (Diagrama Entidade-Relacionamento) com diagrama Mermaid.
- [`docs/banco-de-dados.md`](docs/banco-de-dados.md) — conexão, `DATABASE_URL`, migrations.
- [`docs/backend.md`](docs/backend.md) — como rodar, endpoints, estrutura de pastas.
- [`docs/regras.md`](docs/regras.md) — regras de negócio e de implementação.
- [`docs/pipeline.md`](docs/pipeline.md) — pipeline CI/CD.
- [`docs/tarefas.md`](docs/tarefas.md) — tarefas executadas, ligadas aos requisitos.

## Limitações conhecidas

- Sem autenticação e sem multi-tenant (fora de escopo).
- Sem gateway de pagamento real (métodos Pix/cartão/boleto apenas registrados).
- Concorrência no estoque sem lock otimista (ver `docs/regras.md`).
