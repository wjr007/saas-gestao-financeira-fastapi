"""Testes de API via TestClient (specs/05-testes.md)."""

import uuid


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_db_health(client):
    resp = client.get("/db")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.json()["database"] == "sqlite"


def test_create_product(client):
    resp = client.post(
        "/products",
        json={"name": "Plano Pro", "description": "Mensal", "price_cents": 4990, "stock": 5},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Plano Pro"
    assert body["price_cents"] == 4990
    assert body["stock"] == 5
    assert body["active"] is True


def test_create_product_invalid(client):
    resp = client.post("/products", json={"name": "X", "price_cents": 0, "stock": 1})
    assert resp.status_code == 422
    resp = client.post("/products", json={"name": "", "price_cents": 100})
    assert resp.status_code == 422


def test_list_products(client, api_product):
    resp = client.get("/products")
    assert resp.status_code == 200
    assert any(p["id"] == api_product["id"] for p in resp.json())


def test_get_product_not_found(client):
    resp = client.get(f"/products/{uuid.uuid4()}")
    assert resp.status_code == 404
    assert resp.json()["code"] == "NOT_FOUND"


def test_error_body_shape(client):
    resp = client.get(f"/orders/{uuid.uuid4()}")
    assert resp.status_code == 404
    body = resp.json()
    assert set(body.keys()) == {"detail", "code"}


def test_create_order_flow(client, api_product):
    resp = client.post(
        "/orders", json={"items": [{"product_id": api_product["id"], "quantity": 2}]}
    )
    assert resp.status_code == 201
    order = resp.json()
    assert order["total_cents"] == 2 * 4990
    assert order["status"] == "created"

    # Estoque baixado de 10 para 8.
    product = client.get(f"/products/{api_product['id']}").json()
    assert product["stock"] == 8

    # Pedido com estoque insuficiente → 409 e estoque intacto.
    resp = client.post(
        "/orders", json={"items": [{"product_id": api_product["id"], "quantity": 99}]}
    )
    assert resp.status_code == 409
    assert resp.json()["code"] == "BUSINESS_RULE"

    # Pedido com lista vazia → 422.
    resp = client.post("/orders", json={"items": []})
    assert resp.status_code == 422


def test_payment_flow(client, api_order):
    order_id = api_order["id"]
    total = api_order["total_cents"]

    # Valor errado → 409.
    resp = client.post(
        f"/orders/{order_id}/payments",
        json={"amount_cents": total - 1, "method": "pix"},
    )
    assert resp.status_code == 409

    # Pagamento correto → 201 pending.
    resp = client.post(
        f"/orders/{order_id}/payments",
        json={"amount_cents": total, "method": "pix"},
    )
    assert resp.status_code == 201
    payment = resp.json()
    assert payment["status"] == "pending"

    # Aprovar → pedido pago.
    resp = client.post(f"/payments/{payment['id']}/approve")
    assert resp.status_code == 200
    assert resp.json()["status"] == "approved"
    assert client.get(f"/orders/{order_id}").json()["status"] == "paid"

    # Aprovar de novo → 409.
    resp = client.post(f"/payments/{payment['id']}/approve")
    assert resp.status_code == 409

    # Estornar → pedido volta a created.
    resp = client.post(f"/payments/{payment['id']}/refund")
    assert resp.status_code == 200
    assert resp.json()["status"] == "refunded"
    assert client.get(f"/orders/{order_id}").json()["status"] == "created"


def test_cancel_order_flow(client, api_product, api_order):
    resp = client.post(f"/orders/{api_order['id']}/cancel")
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"
    # Estoque devolvido: 10 - 2 + 2 = 10.
    assert client.get(f"/products/{api_product['id']}").json()["stock"] == 10
    # Cancelar de novo → 409.
    assert client.post(f"/orders/{api_order['id']}/cancel").status_code == 409


def test_openapi_docs_available(client):
    resp = client.get("/openapi.json")
    assert resp.status_code == 200
    assert "/products" in resp.json()["paths"]
