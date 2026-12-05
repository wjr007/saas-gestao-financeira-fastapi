# 03 — Modelo de Domínio

Camada `src/domain/`: entidades e interfaces de repositório. **Regra de
ouro: esta camada não importa FastAPI, SQLAlchemy, Pydantic ou qualquer
framework.** Só Python puro (`dataclasses`, `enum`, `uuid`, `datetime`).

## 3.1 Entidades

### Product (Produto / Catálogo)

| Campo | Tipo | Regras |
|---|---|---|
| `id` | `UUID` | Gerado na criação |
| `name` | `str` | Obrigatório, não vazio |
| `description` | `str \| None` | Opcional |
| `price_cents` | `int` | **Invariante: `> 0`** (INV-01) |
| `stock` | `int` | **Invariante: `>= 0`** (INV-02) |
| `active` | `bool` | Padrão `True`; produto inativo não pode entrar em pedido (RN-01) |
| `created_at` | `datetime` | Gerado na criação (UTC) |

### Order (Pedido)

| Campo | Tipo | Regras |
|---|---|---|
| `id` | `UUID` | Gerado na criação |
| `items` | `list[OrderItem]` | **Invariante: 1 ou mais itens** (INV-03) |
| `status` | `OrderStatus` | Inicial `created` |
| `total_cents` | `int` | Derivado: soma de `quantity × unit_price_cents` dos itens; **nunca informado pelo cliente** (RN-02) |
| `created_at` | `datetime` | Gerado na criação (UTC) |

### OrderItem (Item do pedido — value object)

| Campo | Tipo | Regras |
|---|---|---|
| `product_id` | `UUID` | Deve existir no catálogo (RN-03) |
| `quantity` | `int` | **Invariante: `> 0`** (INV-04) |
| `unit_price_cents` | `int` | Snapshot do preço do produto no momento da criação (RF-05); **invariante `> 0`** |

### Payment (Pagamento)

| Campo | Tipo | Regras |
|---|---|---|
| `id` | `UUID` | Gerado na criação |
| `order_id` | `UUID` | Pedido ao qual pertence |
| `amount_cents` | `int` | **Invariante: igual ao `total_cents` do pedido** (INV-05, RF-09) |
| `method` | `PaymentMethod` | `pix` \| `credit_card` \| `boleto` |
| `status` | `PaymentStatus` | Inicial `pending` |
| `created_at` | `datetime` | Gerado na criação (UTC) |

## 3.2 Enums e máquinas de estado

```text
OrderStatus:    created ──► paid
                     └──► cancelled

PaymentStatus:  pending ──► approved ──► refunded
                     └──► declined
```

Transições permitidas (qualquer outra é erro de domínio
`DomainError` → HTTP `409`, RNF-05):

- Pedido: `created → paid` (só via aprovação de pagamento, RF-10),
  `created → cancelled` (RF-07).
- Pagamento: `pending → approved`, `pending → declined`,
  `approved → refunded` (RF-11).

## 3.3 Regras de negócio

| ID | Regra |
|---|---|
| RN-01 | Só produtos `active` entram em pedidos. Produto inativo no pedido → `DomainError`. |
| RN-02 | O total do pedido é calculado pelo servidor; o cliente nunca envia `total_cents`. |
| RN-03 | Todo item referencia um produto existente; produto inexistente → `NotFoundError` (HTTP 404). |
| RN-04 | Estoque insuficiente em qualquer item impede a criação do pedido inteiro (atomicidade, RF-06). |
| RN-05 | O pagamento só pode ser criado para pedido com status `created`. Pedido `paid` ou `cancelled` → `DomainError` (409). |
| RN-06 | Aprovar pagamento é a única forma de um pedido virar `paid`. |
| RN-07 | Estornar pagamento (`refunded`) devolve o pedido para `created` (o pedido pode ser pago novamente ou cancelado). |
| RN-08 | Cancelar pedido devolve o estoque de todos os itens (RF-07). |

## 3.4 Invariantes

| ID | Invariante |
|---|---|
| INV-01 | `Product.price_cents > 0` |
| INV-02 | `Product.stock >= 0` (o estoque nunca fica negativo) |
| INV-03 | `Order` tem 1 ou mais itens |
| INV-04 | `OrderItem.quantity > 0` e `unit_price_cents > 0` |
| INV-05 | `Payment.amount_cents == Order.total_cents` |

As invariantes são garantidas **na entidade** (construtor/`__post_init__`
levanta `ValueError`/`DomainError`), não apenas na API — assim nenhum
código, presente ou futuro, consegue criar um estado inválido.

## 3.5 Interfaces de repositório (portas de saída)

Definidas em `src/domain/repositories.py`. Os casos de uso dependem só
destas interfaces; a implementação fica em `src/infrastructure/`.

- `ProductRepository`: `save(product)`, `get_by_id(id) -> Product | None`,
  `list_all() -> list[Product]`
- `OrderRepository`: `save(order)`, `get_by_id(id) -> Order | None`,
  `list_all() -> list[Order]`
- `PaymentRepository`: `save(payment)`, `get_by_id(id) -> Payment | None`,
  `list_by_order(order_id) -> list[Payment]`

## 3.6 Erros de domínio

- `DomainError(message)` — regra de negócio violada → HTTP `409`.
- `NotFoundError(message)` — entidade inexistente → HTTP `404`.

Os casos de uso levantam esses erros; a camada de API os traduz para
HTTP (RNF-05). Nenhum erro de domínio vaza como 500.
