# Regras

Este documento consolida as regras de negócio e as regras de
implementação do projeto. A referência normativa é `specs/03-modelo-dominio.md`
(entidades e invariantes) e `specs/02-requisitos.md` (requisitos). Se
houver divergência, a `specs/` prevalece e este documento deve ser
corrigido.

## Requisitos: RF × RNF e fora de escopo

- **Requisitos Funcionais (RF-01 a RF-13)** — o que o sistema faz
  (catálogo, pedidos, pagamentos, healthchecks). Ver
  `specs/02-requisitos.md`, seção 2.1.
- **Requisitos Não Funcionais (RNF-01 a RNF-12)** — como o sistema
  deve se comportar (Clean Architecture, persistência trocável,
  validação, erros previsíveis, testes, CI, base de banco, Alembic,
  logs/CORS/config, documentação viva). Ver `specs/02-requisitos.md`,
  seção 2.2. Os RNFs **são** requisitos: estão implementados e
  verificados — não confundi-los com "fora de escopo".
- **Fora de escopo (FE-01 a FE-08)** — o que **não** será implementado
  nesta versão (auth/JWT, multi-tenant, gateway de pagamento real,
  frontend, e-mail/webhook/NFe, cache/filas, lock de concorrência,
  testes de carga). Ver `specs/02-requisitos.md`, seção 2.3. Nada
  desta lista deve ser implementado por iniciativa; se entrar no
  escopo, vira RF ou RNF novo, com ID novo.

O modelo de dados que sustenta as regras abaixo está no DER,
`specs/06-der.md` (4 tabelas: `products`, `orders`, `order_items`,
`payments`, com relacionamentos e restrições).

## Regras de negócio

| ID | Regra | Onde é aplicada |
|---|---|---|
| RN-01 | Só produtos `active` entram em pedidos. Produto inativo → erro 409. | `CreateOrderUseCase` |
| RN-02 | O total do pedido é calculado pelo servidor; o cliente nunca envia `total_cents`. | `Order.total_cents` (propriedade derivada) |
| RN-03 | Todo item referencia um produto existente; inexistente → 404. | `CreateOrderUseCase` |
| RN-04 | Estoque insuficiente em qualquer item impede o pedido inteiro (atomicidade). | `CreateOrderUseCase` (valida tudo antes de baixar) |
| RN-05 | Pagamento só pode ser criado para pedido `created`. | `CreatePaymentUseCase` |
| RN-06 | Aprovar pagamento é a única forma de um pedido virar `paid`. | `ApprovePaymentUseCase` |
| RN-07 | Estornar pagamento devolve o pedido para `created`. | `RefundPaymentUseCase` |
| RN-08 | Cancelar pedido devolve o estoque de todos os itens. | `CancelOrderUseCase` |

### Máquinas de estado

```text
Pedido:     created ──► paid
                 └──► cancelled

Pagamento:  pending ──► approved ──► refunded
                 └──► declined
```

Transições fora dessas geram `DomainError` → HTTP `409`
(`code: BUSINESS_RULE`).

## Invariantes (garantidas na entidade, não só na API)

| ID | Invariante |
|---|---|
| INV-01 | `Product.price_cents > 0` |
| INV-02 | `Product.stock >= 0` — o estoque nunca fica negativo |
| INV-03 | `Order` tem 1 ou mais itens |
| INV-04 | `OrderItem.quantity > 0` e `unit_price_cents > 0` |
| INV-05 | `Payment.amount_cents == Order.total_cents` |

## Regras de implementação

### Validação

1. **Na borda (Pydantic):** tipos, campos obrigatórios e limites
   (`price_cents > 0`, `quantity > 0`, `method` no enum). Dados
   inválidos → `422`.
2. **Na entidade (`__post_init__`):** invariantes INV-01 a INV-05.
   Nenhum código consegue instanciar uma entidade inválida.
3. **No caso de uso:** regras que dependem de mais de uma entidade
   (estoque, existência de produto, estado do pedido) — levantam
   `DomainError` ou `NotFoundError`.

### Dinheiro

- Sempre `int` em centavos (`price_cents`, `total_cents`,
  `amount_cents`). Nunca `float`, nunca `Decimal` na API.
- O preço do item do pedido é um **snapshot**: copiado do produto no
  momento da criação (RF-05). Mudar o preço do produto depois não
  altera pedidos já criados.

### Estoque

- Baixa na criação do pedido, devolução no cancelamento (RN-08).
- A baixa é feita **após validar todos os itens** — se um item falhar,
  nenhum estoque é tocado (RN-04).

### Erros

- `NotFoundError` → `404 NOT_FOUND`.
- `DomainError` → `409 BUSINESS_RULE`.
- Validação Pydantic → `422` (formato padrão do FastAPI).
- Qualquer outro erro → `500 INTERNAL_ERROR`, logado com stack trace.
- O corpo de erro é sempre `{"detail": "...", "code": "..."}`.

### Código

- Identificadores em inglês; comentários e documentação em português.
- `src/domain/` não importa frameworks (verificado por
  `tests/test_architecture.py`).
- Funções pequenas, um caso de uso por classe em
  `src/application/use_cases.py`.
- Nenhum segredo no código: credenciais só via variáveis de ambiente.

## Limitações conhecidas

- **Concorrência:** dois pedidos simultâneos podem disputar o último
  item em estoque (sem lock otimista). Fora de escopo nesta versão
  (FE-07 em `specs/02-requisitos.md`, seção 2.3) — decisão documentada,
  não um RNF descumprido.
- **Sem autenticação:** qualquer cliente pode chamar qualquer endpoint.
  Fora de escopo (FE-01); não é um RNF — não há requisito de
  autenticação nesta versão.
- **Sem Alembic em dev:** a API cria as tabelas na inicialização; em
  produção use `alembic upgrade head`.
