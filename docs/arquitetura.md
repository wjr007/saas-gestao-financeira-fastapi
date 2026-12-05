# Arquitetura

Fonte da verdade: `specs/` (em especial `01-visao-geral.md` e
`02-requisitos.md`). Este documento explica **como** a arquitetura foi
aplicada no código.

## Camadas

O projeto segue Clean Architecture, com 4 camadas em `src/`:

```text
src/
├── domain/          # Regras de negócio puras (Python puro)
├── application/     # Casos de uso (orquestram o domínio)
├── infrastructure/  # Detalhes: banco (SQLAlchemy), config
└── interface/       # Entrada/saída HTTP: FastAPI, schemas, rotas
```

Diagrama de dependências (as setas apontam para dentro — o domínio
não conhece ninguém):

```text
        ┌─────────────────────────────────┐
        │  interface (FastAPI, Pydantic)  │  ← HTTP, JSON, validação
        └───────────────┬─────────────────┘
                        │ depende de
        ┌───────────────┴─────────────────┐
        │  infrastructure (SQLAlchemy,    │  ← banco, config, logs
        │  repositories, database/)       │
        └───────────────┬─────────────────┘
                        │ depende de
        ┌───────────────┴─────────────────┐
        │  application (casos de uso)     │  ← orquestra domínio + portas
        └───────────────┬─────────────────┘
                        │ depende de
        ┌───────────────┴─────────────────┐
        │  domain (entidades, regras,     │  ← NÃO depende de ninguém
        │  interfaces de repositório)     │
        └─────────────────────────────────┘
```

## Regras de dependência (o que pode depender do quê)

| Camada | Pode importar | NUNCA pode importar |
|---|---|---|
| `domain` | Só Python puro (`dataclasses`, `enum`, `uuid`, `datetime`) | `fastapi`, `sqlalchemy`, `pydantic`, `src.infrastructure`, `src.interface`, `src.application` |
| `application` | `domain` | `fastapi`, `sqlalchemy`, `pydantic`, `src.infrastructure`, `src.interface` |
| `infrastructure` | `domain`, `application` (só tipos, se precisar), `sqlalchemy` | `fastapi`, `src.interface` |
| `interface` | `application`, `domain` (erros), `infrastructure` (sessão/config) | — (é a camada externa) |

> Verificado automaticamente por `tests/test_architecture.py` (RNF-01):
> nenhum arquivo de `src/domain/` pode importar `fastapi`, `sqlalchemy`
> ou `pydantic`.

## Inversão de dependência (portas e adaptadores)

- Os **casos de uso** dependem de **interfaces** definidas no domínio
  (`src/domain/repositories.py`): `ProductRepository`, `OrderRepository`,
  `PaymentRepository`.
- A **implementação** SQLAlchemy dessas interfaces vive em
  `src/infrastructure/repositories_sqlalchemy.py`.
- A **injeção** acontece na camada de interface (`src/interface/api/dependencies.py`):
  cada request abre uma sessão (`get_db`) e monta os repositórios e os
  casos de uso com ela. Trocar SQLite por Postgres (ou por um fake em
  memória, nos testes) não muda nenhuma linha de domínio ou de caso de
  uso (RNF-02).

## Fluxo de uma requisição

```text
HTTP → interface (schema Pydantic valida) → caso de uso (application)
     → entidade (domain: valida invariantes, aplica regras)
     → repositório (interface) → SQLAlchemy (infrastructure) → SQLite/Postgres
     ← entidade ← caso de uso ← schema de resposta ← HTTP
```

Erros de domínio (`DomainError` → 409, `NotFoundError` → 404) são
levantados nos casos de uso e traduzidos para HTTP pelos handlers em
`src/interface/api/errors.py` — a API nunca deixa vazar uma exceção de
domínio como 500 (RNF-05).

## MVC na camada de interface

O padrão MVC (Model–View–Controller) vive **dentro** da camada de
interface — ele organiza a entrada/saída HTTP e **não** substitui a
Clean Architecture. Model = entidades de domínio + modelos SQLAlchemy;
View = schemas Pydantic de request/response e o Swagger em `/docs`;
Controller = os routers em `src/interface/api/routers.py`, que chamam
os casos de uso.

```mermaid
flowchart TD
    Client["Cliente HTTP<br/>(curl, frontend, /docs)"]
    Controller["Controller<br/>routers.py<br/>interface/api/"]
    ViewReq["View (entrada)<br/>schemas de request<br/>ProductCreate, OrderCreate,<br/>PaymentCreate"]
    ViewRes["View (saída)<br/>schemas de response<br/>ProductResponse, OrderResponse,<br/>PaymentResponse + JSON"]
    UseCase["Caso de uso<br/>application/use_cases.py<br/>(orquestra o domínio)"]
    ModelDom["Model (domínio)<br/>entidades domain/entities.py<br/>Product, Order, OrderItem, Payment"]
    ModelDB["Model (persistência)<br/>modelos SQLAlchemy<br/>infrastructure/database/models.py"]
    DB[("Banco<br/>SQLite / Postgres")]

    Client -->|"HTTP + JSON"| Controller
    Controller -->|"valida com"| ViewReq
    Controller -->|"chama, via dependencies.py"| UseCase
    UseCase -->|"aplica regras e invariantes"| ModelDom
    UseCase -->|"salva / lê via repositório"| ModelDB
    ModelDB -->|"SQL"| DB
    UseCase -->|"devolve entidade"| Controller
    Controller -->|"converte entidade em"| ViewRes
    ViewRes -->|"HTTP + JSON"| Client
```

Regra central: o Controller é fino — nenhuma regra de negócio vive
em `routers.py`. Detalhes, mapeamento arquivo a arquivo e o que o MVC
não faz, em [`docs/mvc.md`](mvc.md).

## Decisões registradas

1. **Dinheiro em centavos (`int`)** — nunca `float` (ver `docs/regras.md`).
2. **UUID como `String(36)` no banco** — funciona igual em SQLite e
   Postgres, sem tipo nativo de UUID.
3. **Schema criado por `Base.metadata.create_all` em dev** e por
   **Alembic** em produção — ver `docs/banco-de-dados.md`.
4. **Sessão por request** — `get_db` abre a sessão, faz `commit`/`rollback`
   no caso de uso e fecha ao fim do request (RNF-09).
5. **Sem autenticação nesta versão** — fora de escopo (ver `specs/01-visao-geral.md`).
