# 06 — DER (Diagrama Entidade-Relacionamento)

Fonte da verdade do modelo de dados, junto com
[`03-modelo-dominio.md`](03-modelo-dominio.md) (entidades, regras e
invariantes) e [`02-requisitos.md`](02-requisitos.md) (RF/RNF e fora de
escopo). O DER **deve** corresponder exatamente às 4 tabelas criadas
pela migration inicial `alembic/versions/0001_initial.py` e aos modelos
em `src/infrastructure/database/models.py`. Se o banco mudar, este
documento muda junto (RNF-12).

> Convenções: UUIDs são guardados como `String(36)` para funcionar
> igual em SQLite e Postgres. Valores monetários são `int` em centavos.
> `total_cents` do pedido **não é coluna**: é derivado da soma dos
> itens (RN-02).

## 6.1 Diagrama (Mermaid)

```mermaid
erDiagram
    products {
        string id PK "UUID, String(36)"
        string name "String(200), NOT NULL"
        string description "Text, NULL"
        int price_cents "Integer, NOT NULL, > 0"
        int stock "Integer, NOT NULL, >= 0, default 0"
        boolean active "Boolean, NOT NULL, default true"
        datetime created_at "DateTime, NOT NULL"
    }
    orders {
        string id PK "UUID, String(36)"
        string status "String(20), NOT NULL, default 'created'"
        datetime created_at "DateTime, NOT NULL"
    }
    order_items {
        string id PK "UUID, String(36)"
        string order_id FK "String(36), NOT NULL, FK -> orders.id"
        string product_id "String(36), NOT NULL, referencia logica a products.id, SEM FK"
        int quantity "Integer, NOT NULL, > 0"
        int unit_price_cents "Integer, NOT NULL, > 0, snapshot do preco"
    }
    payments {
        string id PK "UUID, String(36)"
        string order_id FK "String(36), NOT NULL, FK -> orders.id"
        int amount_cents "Integer, NOT NULL, == total do pedido"
        string method "String(20), NOT NULL, pix | credit_card | boleto"
        string status "String(20), NOT NULL, default 'pending'"
        datetime created_at "DateTime, NOT NULL"
    }

    orders ||--o{ order_items : "tem 1..N"
    orders ||--o{ payments : "tem 0..N"
    products ||--o{ order_items : "aparece em 0..N (referencia logica, sem FK)"
```

## 6.2 Entidades e atributos

### `products` — catálogo (RF-01 a RF-03)

| Coluna | Tipo (SQLAlchemy / migration) | Nulo? | Padrão | Chave |
|---|---|---|---|---|
| `id` | `String(36)` | NOT NULL | `uuid4()` | PK |
| `name` | `String(200)` | NOT NULL | — | — |
| `description` | `Text` | NULL | `NULL` | — |
| `price_cents` | `Integer` | NOT NULL | — | — |
| `stock` | `Integer` | NOT NULL | `0` | — |
| `active` | `Boolean` | NOT NULL | `True` | — |
| `created_at` | `DateTime` | NOT NULL | `utcnow()` | — |

Regras ligadas: INV-01 (`price_cents > 0`), INV-02 (`stock >= 0`),
RN-01 (só produto `active` entra em pedido).

### `orders` — pedido (RF-04 a RF-07)

| Coluna | Tipo (SQLAlchemy / migration) | Nulo? | Padrão | Chave |
|---|---|---|---|---|
| `id` | `String(36)` | NOT NULL | `uuid4()` | PK |
| `status` | `String(20)` | NOT NULL | `'created'` | — |
| `created_at` | `DateTime` | NOT NULL | `utcnow()` | — |

`status` admite `created`, `paid`, `cancelled` (ver máquina de estado
em `03-modelo-dominio.md`, seção 3.2). **Não há coluna de total**:
`total_cents` é derivado — soma de `quantity × unit_price_cents` dos
itens (RN-02, INV-03: 1 ou mais itens por pedido).

### `order_items` — item do pedido (RF-04 a RF-06)

| Coluna | Tipo (SQLAlchemy / migration) | Nulo? | Padrão | Chave |
|---|---|---|---|---|
| `id` | `String(36)` | NOT NULL | `uuid4()` | PK |
| `order_id` | `String(36)` | NOT NULL | — | FK → `orders.id` |
| `product_id` | `String(36)` | NOT NULL | — | referência lógica a `products.id` — **sem FK** |
| `quantity` | `Integer` | NOT NULL | — | — |
| `unit_price_cents` | `Integer` | NOT NULL | — | — |

Regras ligadas: INV-04 (`quantity > 0`, `unit_price_cents > 0`),
RF-05 (snapshot do preço no momento da criação), RN-03 (o produto
deve existir — verificado no caso de uso, não pelo banco, porque não
há FK).

### `payments` — pagamento (RF-08 a RF-11)

| Coluna | Tipo (SQLAlchemy / migration) | Nulo? | Padrão | Chave |
|---|---|---|---|---|
| `id` | `String(36)` | NOT NULL | `uuid4()` | PK |
| `order_id` | `String(36)` | NOT NULL | — | FK → `orders.id` |
| `amount_cents` | `Integer` | NOT NULL | — | — |
| `method` | `String(20)` | NOT NULL | — | — |
| `status` | `String(20)` | NOT NULL | `'pending'` | — |
| `created_at` | `DateTime` | NOT NULL | `utcnow()` | — |

Regras ligadas: INV-05 (`amount_cents == total_cents` do pedido),
`method` em `pix | credit_card | boleto`, `status` em
`pending | approved | declined | refunded` (máquina de estado em
`03-modelo-dominio.md`, seção 3.2).

## 6.3 Relacionamentos

| # | Relacionamento | Cardinalidade | Tipo no banco | Regra |
|---|---|---|---|---|
| R-01 | `orders` → `order_items` | **1:N** — um pedido tem 1..N itens; cada item pertence a exatamente 1 pedido | FK `order_items.order_id → orders.id` | INV-03 (pedido sem item não existe); no ORM, `cascade="all, delete-orphan"` em `OrderModel.items` — apagar o pedido apaga os itens |
| R-02 | `orders` → `payments` | **1:N** — um pedido tem 0..N pagamentos; cada pagamento pertence a exatamente 1 pedido | FK `payments.order_id → orders.id` | RN-05 (pagamento só para pedido `created`); um pedido pode ter vários pagamentos registrados, mas só um `approved` o marca como `paid` (RF-10) |
| R-03 | `products` → `order_items` | **1:N (lógica)** — um produto aparece em 0..N itens; cada item referencia exatamente 1 produto | **Sem FK** — `order_items.product_id` é `String(36)` sem `ForeignKey` | RN-03: a existência do produto é verificada no caso de uso (`CreateOrderUseCase` retorna 404 se inexistente). Decisão deliberada: o item guarda o snapshot do preço, então o pedido sobrevive mesmo se o produto for alterado depois (RF-05) |

Não há outros relacionamentos: não existe tabela de usuários,
clientes, tenants ou categorias nesta versão (ver fora de escopo,
`02-requisitos.md`, seção 2.3, FE-01/FE-02).

## 6.4 Restrições — onde cada uma vive

Nem tudo que é regra de negócio vira restrição de banco. A tabela
abaixo diz onde cada restrição é garantida, para ninguém procurar no
lugar errado:

| Restrição | Garantida em |
|---|---|
| PK em `id` de todas as tabelas | Banco (migration `0001`) |
| FK `order_items.order_id → orders.id` | Banco (migration `0001`) |
| FK `payments.order_id → orders.id` | Banco (migration `0001`) |
| `product_id` existe no catálogo (RN-03) | Caso de uso (`CreateOrderUseCase`), não no banco — sem FK, por decisão (R-03) |
| `price_cents > 0`, `stock >= 0` (INV-01, INV-02) | Entidade `Product` (`__post_init__`) + validação Pydantic na borda (422) |
| `quantity > 0`, `unit_price_cents > 0` (INV-04) | Entidade `OrderItem` + validação Pydantic na borda (422) |
| `amount_cents == total_cents` (INV-05) | Entidade/caso de uso `CreatePaymentUseCase` (409 se diferente, RF-09) |
| Pedido com 1+ itens (INV-03) | Entidade `Order` + schema `OrderCreate` (`min_length=1`, 422) |
| `total_cents` derivado, nunca gravado | Por construção: não existe coluna de total em `orders` (RN-02) |
| Preço snapshot (RF-05) | Caso de uso copia `product.price_cents` para `unit_price_cents` na criação |
| Estoque nunca negativo (INV-02) | Entidade + validação de estoque no caso de uso antes da baixa (RF-06) |

## 6.5 Correspondência código ↔ DER

| Tabela | Modelo SQLAlchemy | Migration | Entidade de domínio |
|---|---|---|---|
| `products` | `ProductModel` | `0001_initial.py` | `Product` (`src/domain/entities.py`) |
| `orders` | `OrderModel` | `0001_initial.py` | `Order` |
| `order_items` | `OrderItemModel` | `0001_initial.py` | `OrderItem` (value object dentro de `Order`) |
| `payments` | `PaymentModel` | `0001_initial.py` | `Payment` |

Verificação: `tests/test_database.py::test_alembic_migration_creates_tables`
prova que `alembic upgrade head` cria exatamente estas 4 tabelas em
um banco vazio. Detalhes de conexão e migrations em
[`docs/banco-de-dados.md`](../docs/banco-de-dados.md).
