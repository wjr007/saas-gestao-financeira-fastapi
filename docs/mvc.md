# MVC neste projeto

> MVC (Model–View–Controller) **não** é a arquitetura do projeto. A
> arquitetura é **Clean Architecture** (ver
> [`docs/arquitetura.md`](arquitetura.md) e `specs/01-visao-geral.md`).
> O MVC vive **dentro** da camada de interface/adaptadores da Clean
> Architecture — é o padrão que organiza a entrada e a saída HTTP.
> Ele não substitui as camadas `domain`, `application` e
> `infrastructure`, e nenhuma regra de negócio vive no MVC.

## O diagrama (Mermaid)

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

## Mapeamento: cada letra do MVC no código real

| Papel no MVC | O que é neste projeto | Arquivo(s) |
|---|---|---|
| **Model** — domínio | Entidades com regras e invariantes (`Product`, `Order`, `OrderItem`, `Payment`), enums e erros de domínio | `src/domain/entities.py`, `src/domain/repositories.py` (interfaces) |
| **Model** — persistência | Modelos SQLAlchemy que espelham as entidades no banco (`ProductModel`, `OrderModel`, `OrderItemModel`, `PaymentModel`) e os repositórios que os usam | `src/infrastructure/database/models.py`, `src/infrastructure/repositories_sqlalchemy.py` |
| **View** — entrada | Schemas Pydantic de request: validam tipos e limites na borda (RNF-04) e geram a documentação OpenAPI | `src/interface/api/schemas.py` — `ProductCreate`, `OrderCreate`, `OrderItemCreate`, `PaymentCreate` |
| **View** — saída | Schemas Pydantic de response: o formato JSON que o cliente recebe, e a documentação interativa em `/docs` (Swagger) | `src/interface/api/schemas.py` — `ProductResponse`, `OrderResponse`, `OrderItemResponse`, `PaymentResponse`, `HealthResponse`, `DbHealthResponse` |
| **Controller** | Routers FastAPI: recebem o HTTP, validam com o schema de entrada, chamam o caso de uso e convertem a entidade devolvida no schema de saída | `src/interface/api/routers.py` — funções `_product_response`, `_order_response`, `_payment_response` e as rotas `/products`, `/orders`, `/payments`, `/health`, `/db` |

A "cola" entre Controller e caso de uso é
`src/interface/api/dependencies.py`: cada request abre uma sessão
(`get_db`, RNF-09) e monta os repositórios e os casos de uso com ela.
O Controller nunca instancia um repositório nem abre sessão
diretamente.

## Fluxo de uma requisição (exemplo: criar pedido)

1. **Cliente** envia `POST /orders` com JSON (`OrderCreate`).
2. **Controller** (`routers.py::create_order`) recebe o request; o
   FastAPI valida o JSON contra o schema de entrada (**View** de
   entrada) — dado inválido retorna `422` antes de qualquer regra.
3. **Controller** converte o payload em `CreateOrderInput` (DTO da
   aplicação) e chama `CreateOrderUseCase` — ele não sabe como o
   pedido é criado, só quem cria.
4. **Caso de uso** (`application/`) orquestra: busca os produtos,
   aplica as regras (RN-01 a RN-04), cria a entidade `Order`
   (**Model** de domínio, que garante as invariantes) e persiste via
   repositório (**Model** de persistência → banco).
5. **Controller** recebe a entidade de volta e a converte com
   `_order_response` no schema `OrderResponse` (**View** de saída).
6. **Cliente** recebe `201` com o JSON do pedido.

Erros seguem o mesmo caminho ao contrário: `DomainError`/`NotFoundError`
levantados no caso de uso são traduzidos para HTTP (`409`/`404`) pelos
handlers em `src/interface/api/errors.py` (RNF-05).

## Onde o MVC mora na Clean Architecture

```text
Clean Architecture (o projeto inteiro)
│
├── domain/          ← Model de domínio (regras puras, sem framework)
├── application/     ← Casos de uso (orquestram o Model) — NÃO é MVC
├── infrastructure/  ← Model de persistência, banco, config
└── interface/       ← AQUI vive o MVC:
                       Controller = routers.py
                       View       = schemas.py (+ /docs)
                       (o Model que ele usa vem de domain/application)
```

Ou seja: o MVC é um padrão **da camada externa**. As camadas internas
(`domain` e `application`) não sabem que existe HTTP, JSON ou FastAPI
— e é por isso que os testes de casos de uso usam repositórios em
memória (fakes) e passam sem subir a API (RNF-02, `specs/05-testes.md`).

## O que o MVC NÃO faz aqui (regras)

- **Controller não tem regra de negócio.** Nenhum `if` de estoque,
  preço ou estado de pedido vive em `routers.py` — isso é do caso de
  uso e da entidade. O docstring de `routers.py` diz isso
  explicitamente: *"Nenhuma regra de negócio vive aqui."*
- **Controller não acessa o banco.** Ele recebe a sessão pronta via
  `Depends(get_db)` e a entrega ao caso de uso via `dependencies.py`.
- **View não decide nada.** O schema só valida formato e limites
  (RNF-04); a decisão (ex.: "estoque insuficiente") é do domínio e
  retorna `409`, não `422`.
- **Model de domínio não conhece a View.** A entidade `Order` não
  importa Pydantic nem FastAPI (verificado por
  `tests/test_architecture.py`, RNF-01). O Controller é quem traduz
  entidade → schema, nunca o contrário.

## Divergências conhecidas

Nenhuma encontrada nesta revisão: `routers.py` e `schemas.py`
correspondem aos contratos em `specs/04-api.md`, e os modelos
SQLAlchemy correspondem às entidades em `specs/03-modelo-dominio.md`
e ao DER em `specs/06-der.md`. Se um endpoint novo for criado, ele
deve seguir este mesmo padrão (Controller fino → caso de uso → Model)
e a spec deve ser atualizada primeiro (SDD).
