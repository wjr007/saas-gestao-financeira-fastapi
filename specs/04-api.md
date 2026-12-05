# 04 — Contratos da API

Base: `/` · Formato: JSON · Autenticação: nenhuma nesta versão (fora de
escopo, ver `01-visao-geral.md`).

**Convenção de erros (RNF-05):** todo erro retorna um corpo JSON com
`detail` (mensagem legível) e `code` (código estável para o cliente):

```json
{ "detail": "Produto não encontrado", "code": "NOT_FOUND" }
```

| Situação | HTTP | `code` |
|---|---|---|
| Entidade inexistente | 404 | `NOT_FOUND` |
| Regra de negócio violada | 409 | `BUSINESS_RULE` |
| Validação de entrada (tipo, campo obrigatório, limites) | 422 | gerado pelo FastAPI (`detail` é lista) |
| Erro inesperado | 500 | `INTERNAL_ERROR` |

> Os valores monetários são sempre `int` em centavos (`price_cents`,
> `total_cents`, `amount_cents`). O cliente nunca envia o total.

## 4.1 Saúde

### `GET /health` — RF-12

Resposta `200`:

```json
{ "status": "ok" }
```

### `GET /db` — RF-13, RNF-09

Healthcheck da conexão com o banco: executa `SELECT 1` na sessão.

Resposta `200` (banco acessível):

```json
{ "status": "ok", "database": "sqlite" }
```

Resposta `503` (banco indisponível):

```json
{ "detail": "Banco de dados indisponível", "code": "DB_UNAVAILABLE" }
```

O campo `database` informa apenas o dialeto (`sqlite` ou
`postgresql`) — nunca a URL, o host ou credenciais.

## 4.2 Catálogo — RF-01, RF-02, RF-03

### `POST /products` — RF-01

Request:

```json
{ "name": "Plano Pro mensal", "description": "Assinatura mensal", "price_cents": 4990, "stock": 100 }
```

- `name`: string, obrigatório, não vazio.
- `description`: string, opcional (`null` por padrão).
- `price_cents`: int, obrigatório, `> 0`.
- `stock`: int, opcional, `>= 0` (padrão `0`).

Resposta `201`:

```json
{
  "id": "3f8a…", "name": "Plano Pro mensal", "description": "Assinatura mensal",
  "price_cents": 4990, "stock": 100, "active": true,
  "created_at": "2026-12-05T15:00:00Z"
}
```

Erros: `422` se `price_cents <= 0`, `stock < 0` ou `name` vazio.

### `GET /products` — RF-02

Resposta `200`: lista de produtos no mesmo formato de `POST /products`.

### `GET /products/{id}` — RF-03

Resposta `200`: produto. Erro: `404 NOT_FOUND` se o id não existir.

## 4.3 Pedidos — RF-04 a RF-07

### `POST /orders` — RF-04, RF-05, RF-06

Request:

```json
{
  "items": [
    { "product_id": "3f8a…", "quantity": 2 },
    { "product_id": "7c1b…", "quantity": 1 }
  ]
}
```

- `items`: lista, obrigatória, com 1 ou mais itens.
- `quantity`: int, `> 0`.

Resposta `201`:

```json
{
  "id": "9d2e…", "status": "created", "total_cents": 12970,
  "items": [
    { "product_id": "3f8a…", "quantity": 2, "unit_price_cents": 4990 },
    { "product_id": "7c1b…", "quantity": 1, "unit_price_cents": 2990 }
  ],
  "created_at": "2026-12-05T15:00:00Z"
}
```

Erros: `404 NOT_FOUND` (produto inexistente), `409 BUSINESS_RULE`
(estoque insuficiente, produto inativo), `422` (lista vazia,
`quantity <= 0`).

### `GET /orders` — lista de pedidos (mesmo formato de `POST /orders`)

### `GET /orders/{id}` — pedido por id; `404 NOT_FOUND` se inexistente.

### `POST /orders/{id}/cancel` — RF-07

Sem corpo. Resposta `200` com o pedido em status `cancelled` (e o
estoque devolvido). Erros: `404 NOT_FOUND`; `409 BUSINESS_RULE` se o
pedido não estiver `created`.

## 4.4 Pagamentos — RF-08 a RF-11

### `POST /orders/{id}/payments` — RF-08, RF-09

Request:

```json
{ "amount_cents": 12970, "method": "pix" }
```

- `amount_cents`: int, obrigatório, `> 0`.
- `method`: `pix` | `credit_card` | `boleto`.

Resposta `201`:

```json
{
  "id": "b41c…", "order_id": "9d2e…", "amount_cents": 12970,
  "method": "pix", "status": "pending",
  "created_at": "2026-12-05T15:00:00Z"
}
```

Erros: `404 NOT_FOUND` (pedido inexistente); `409 BUSINESS_RULE`
(valor diferente do total do pedido, ou pedido não está `created`);
`422` (método inválido).

### `GET /orders/{id}/payments`

Resposta `200`: lista de pagamentos do pedido. `404 NOT_FOUND` se o
pedido não existir.

### `POST /payments/{id}/approve` — RF-10

Sem corpo. Resposta `200` com o pagamento `approved` (e o pedido passa
a `paid`). Erros: `404 NOT_FOUND`; `409 BUSINESS_RULE` se o pagamento
não estiver `pending`.

### `POST /payments/{id}/decline` — RF-11

Sem corpo. Resposta `200` com o pagamento `declined`. Erros: `404`;
`409` se não estiver `pending`.

### `POST /payments/{id}/refund` — RF-11

Sem corpo. Resposta `200` com o pagamento `refunded` (e o pedido volta
para `created`). Erros: `404`; `409` se o pagamento não estiver
`approved`.

## 4.5 Documentação

OpenAPI/Swagger gerada automaticamente pelo FastAPI em `/docs`
(RNF-06). Os schemas acima são a referência; em caso de divergência,
a especificação aqui prevalece e o código deve ser corrigido.
