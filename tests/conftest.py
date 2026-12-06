"""Fixtures compartilhadas.

- Fakes em memória para os testes de casos de uso (RNF-02: a lógica não
  depende do SQLite).
- TestClient com banco SQLite temporário para os testes de API.
"""

from __future__ import annotations

import os
import sys
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.domain.entities import Order, Payment, Product
from src.infrastructure.database.base import Base
from src.infrastructure.database.session import get_db
from src.main import create_app


# ------------------------------------------------------------- fakes (memória)
class FakeProductRepository:
    def __init__(self, products: list[Product] | None = None) -> None:
        self._by_id: dict[uuid.UUID, Product] = {p.id: p for p in (products or [])}

    def save(self, product: Product) -> Product:
        self._by_id[product.id] = product
        return product

    def get_by_id(self, product_id: uuid.UUID) -> Product | None:
        return self._by_id.get(product_id)

    def list_all(self) -> list[Product]:
        return list(self._by_id.values())


class FakeOrderRepository:
    def __init__(self) -> None:
        self._by_id: dict[uuid.UUID, Order] = {}

    def save(self, order: Order) -> Order:
        self._by_id[order.id] = order
        return order

    def get_by_id(self, order_id: uuid.UUID) -> Order | None:
        return self._by_id.get(order_id)

    def list_all(self) -> list[Order]:
        return list(self._by_id.values())


class FakePaymentRepository:
    def __init__(self) -> None:
        self._by_id: dict[uuid.UUID, Payment] = {}

    def save(self, payment: Payment) -> Payment:
        self._by_id[payment.id] = payment
        return payment

    def get_by_id(self, payment_id: uuid.UUID) -> Payment | None:
        return self._by_id.get(payment_id)

    def list_by_order(self, order_id: uuid.UUID) -> list[Payment]:
        return [p for p in self._by_id.values() if p.order_id == order_id]


@pytest.fixture
def products_repo() -> FakeProductRepository:
    return FakeProductRepository()


@pytest.fixture
def orders_repo() -> FakeOrderRepository:
    return FakeOrderRepository()


@pytest.fixture
def payments_repo() -> FakePaymentRepository:
    return FakePaymentRepository()


def make_product(name: str = "Plano Pro", price_cents: int = 4990, stock: int = 10) -> Product:
    return Product(name=name, price_cents=price_cents, stock=stock)


# ------------------------------------------------------- TestClient (SQLite)
@pytest.fixture
def client(tmp_path):
    """App real com SQLite em arquivo temporário (nunca o app.db)."""
    db_file = tmp_path / "test.db"
    engine = create_engine(
        f"sqlite:///{db_file}", connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def api_product(client) -> dict:
    resp = client.post(
        "/products",
        json={"name": "Plano Pro", "price_cents": 4990, "stock": 10},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture
def api_order(client, api_product) -> dict:
    resp = client.post(
        "/orders",
        json={"items": [{"product_id": api_product["id"], "quantity": 2}]},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()
