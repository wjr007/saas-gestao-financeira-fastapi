# 05 — Plano de Testes

Como rodar: `pytest` (ver README). Os testes usam banco SQLite em
memória / arquivo temporário — nunca o `app.db` de desenvolvimento.

## 5.1 Estratégia

| Camada | Tipo de teste | Onde |
|---|---|---|
| Domínio | Testes unitários das entidades e invariantes | `tests/test_domain.py` |
| Casos de uso | Testes unitários com repositórios em memória (fakes) | `tests/test_use_cases.py` |
| API | Testes de integração via `TestClient` do FastAPI | `tests/test_api.py` |
| Arquitetura | Teste que prova que o domínio não importa frameworks | `tests/test_architecture.py` |

Os testes de casos de uso usam **fakes em memória** (não SQLite) para
provar que a lógica não depende da persistência (RNF-02). Os testes de
API usam o app real com SQLite em arquivo temporário.

## 5.2 Critérios de aceitação por requisito

| Req. | Teste(s) | O que prova |
|---|---|---|
| RF-01 | `test_api.py::test_create_product` | Criação retorna 201 com os campos; preço `<= 0` retorna 422 |
| RF-02 | `test_api.py::test_list_products` | Lista contém os produtos criados |
| RF-03 | `test_api.py::test_get_product_not_found` | Id inexistente → 404 `NOT_FOUND` |
| RF-04 | `test_use_cases.py::test_create_order_total` | Total = soma `qtd × preço`; status `created` |
| RF-05 | `test_use_cases.py::test_create_order_price_snapshot` | Mudar o preço do produto depois não altera o pedido já criado |
| RF-06 | `test_use_cases.py::test_create_order_insufficient_stock` | Estoque insuficiente → erro, pedido não criado, estoque intacto |
| RF-06 | `test_use_cases.py::test_create_order_decreases_stock` | Estoque baixado na criação |
| RF-07 | `test_use_cases.py::test_cancel_order_restores_stock` | Cancelar devolve o estoque; cancelar pedido pago → 409 |
| RF-08 | `test_use_cases.py::test_create_payment_pending` | Pagamento criado com status `pending` e método válido |
| RF-09 | `test_use_cases.py::test_create_payment_wrong_amount` | Valor diferente do total → 409, nenhum pagamento registrado |
| RF-10 | `test_use_cases.py::test_approve_payment_marks_order_paid` | Aprovar → pagamento `approved` e pedido `paid` |
| RF-11 | `test_use_cases.py::test_decline_and_refund_payment` | Recusar só de `pending`; estornar só de `approved` e pedido volta a `created` |
| RF-12 | `test_api.py::test_health` | `GET /health` → 200 `{"status": "ok"}` |
| RF-13 | `test_api.py::test_db_health` | `GET /db` → 200 com `database: sqlite` no banco de teste |
| RNF-01 | `test_architecture.py::test_domain_has_no_framework_imports` | `src/domain/` não importa `fastapi`, `sqlalchemy` ou `pydantic` |
| RNF-09 | `test_api.py::test_db_health` + `test_database.py` | Sessão por request e `DATABASE_URL` respeitada (banco de teste isolado do `app.db`) |
| RNF-10 | `test_database.py::test_alembic_migration_creates_tables` | `alembic upgrade head` cria as 4 tabelas em banco vazio |
| RNF-02 | `test_use_cases.py` (fakes em memória) | Casos de uso funcionam sem SQLite |
| RNF-04 | `test_api.py::test_create_product_invalid` | Dados inválidos → 422 |
| RNF-05 | `test_api.py::test_error_body_shape` | Erros 404/409 têm corpo `{"detail", "code"}` |

## 5.3 Casos de borda obrigatórios

1. Pedido com lista de itens vazia → `422`.
2. Pedido com quantidade `0` ou negativa → `422`.
3. Pedido com produto inexistente → `404` (e nenhum estoque é tocado).
4. Dois itens do mesmo produto no mesmo pedido somam as quantidades na
   baixa de estoque.
5. Pagamento de pedido cancelado → `409`.
6. Aprovar o mesmo pagamento duas vezes → `409` na segunda.
7. Estornar pagamento `pending` → `409`.

## 5.4 O que NÃO é testado nesta versão

- Concorrência (dois pedidos simultâneos disputando o último item em
  estoque) — fora de escopo; documentado como limitação no README.
- Performance / carga.
- Gateway de pagamento real (fora de escopo).
