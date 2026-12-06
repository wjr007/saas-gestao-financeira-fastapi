"""Repositórios SQLAlchemy — implementação das interfaces do domínio
(src/domain/repositories.py). Camada infrastructure: é aqui, e só aqui,
que o código conhece o SQLAlchemy.

Mapeamento model <-> entidade feito à mão, para o domínio continuar
independente do ORM.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from src.domain.entities import (
    Order,
    OrderItem,
    OrderStatus,
    Payment,
    PaymentMethod,
    PaymentStatus,
    Product,
)
from src.domain.repositories import (
    OrderRepository,
    PaymentRepository,
    ProductRepository,
)
from src.infrastructure.database.models import (
    OrderItemModel,
    OrderModel,
    PaymentModel,
    ProductModel,
)


def _to_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


# ------------------------------------------------------------------ produto
def _product_to_entity(model: ProductModel) -> Product:
    return Product(
        id=uuid.UUID(model.id),
        name=model.name,
        description=model.description,
        price_cents=model.price_cents,
        stock=model.stock,
        active=model.active,
        created_at=_to_utc(model.created_at),
    )


def _product_to_model(product: Product) -> ProductModel:
    return ProductModel(
        id=str(product.id),
        name=product.name,
        description=product.description,
        price_cents=product.price_cents,
        stock=product.stock,
        active=product.active,
        created_at=product.created_at.replace(tzinfo=None),
    )


class ProductRepositorySQLAlchemy(ProductRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, product: Product) -> Product:
        model = self._session.get(ProductModel, str(product.id))
        if model is None:
            model = _product_to_model(product)
            self._session.add(model)
        else:
            model.name = product.name
            model.description = product.description
            model.price_cents = product.price_cents
            model.stock = product.stock
            model.active = product.active
        self._session.commit()
        self._session.refresh(model)
        return _product_to_entity(model)

    def get_by_id(self, product_id: uuid.UUID) -> Product | None:
        model = self._session.get(ProductModel, str(product_id))
        return _product_to_entity(model) if model else None

    def list_all(self) -> list[Product]:
        models = (
            self._session.query(ProductModel).order_by(ProductModel.created_at).all()
        )
        return [_product_to_entity(m) for m in models]


# ------------------------------------------------------------------- pedido
def _order_to_entity(model: OrderModel) -> Order:
    return Order(
        id=uuid.UUID(model.id),
        items=[
            OrderItem(
                product_id=uuid.UUID(item.product_id),
                quantity=item.quantity,
                unit_price_cents=item.unit_price_cents,
            )
            for item in model.items
        ],
        status=OrderStatus(model.status),
        created_at=_to_utc(model.created_at),
    )


class OrderRepositorySQLAlchemy(OrderRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, order: Order) -> Order:
        model = self._session.get(OrderModel, str(order.id))
        if model is None:
            model = OrderModel(
                id=str(order.id),
                status=order.status.value,
                created_at=order.created_at.replace(tzinfo=None),
            )
            self._session.add(model)
            self._session.flush()
        else:
            model.status = order.status.value
            # Recria os itens (o pedido não muda de itens, mas a
            # recriação mantém o save idempotente).
            for item in list(model.items):
                self._session.delete(item)
            self._session.flush()
        for item in order.items:
            self._session.add(
                OrderItemModel(
                    order_id=str(order.id),
                    product_id=str(item.product_id),
                    quantity=item.quantity,
                    unit_price_cents=item.unit_price_cents,
                )
            )
        self._session.commit()
        self._session.refresh(model)
        return _order_to_entity(model)

    def get_by_id(self, order_id: uuid.UUID) -> Order | None:
        model = self._session.get(OrderModel, str(order_id))
        return _order_to_entity(model) if model else None

    def list_all(self) -> list[Order]:
        models = (
            self._session.query(OrderModel).order_by(OrderModel.created_at).all()
        )
        return [_order_to_entity(m) for m in models]


# --------------------------------------------------------------- pagamento
def _payment_to_entity(model: PaymentModel) -> Payment:
    return Payment(
        id=uuid.UUID(model.id),
        order_id=uuid.UUID(model.order_id),
        amount_cents=model.amount_cents,
        method=PaymentMethod(model.method),
        status=PaymentStatus(model.status),
        created_at=_to_utc(model.created_at),
    )


class PaymentRepositorySQLAlchemy(PaymentRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, payment: Payment) -> Payment:
        model = self._session.get(PaymentModel, str(payment.id))
        if model is None:
            model = PaymentModel(
                id=str(payment.id),
                order_id=str(payment.order_id),
                amount_cents=payment.amount_cents,
                method=payment.method.value,
                status=payment.status.value,
                created_at=payment.created_at.replace(tzinfo=None),
            )
            self._session.add(model)
        else:
            model.amount_cents = payment.amount_cents
            model.method = payment.method.value
            model.status = payment.status.value
        self._session.commit()
        self._session.refresh(model)
        return _payment_to_entity(model)

    def get_by_id(self, payment_id: uuid.UUID) -> Payment | None:
        model = self._session.get(PaymentModel, str(payment_id))
        return _payment_to_entity(model) if model else None

    def list_by_order(self, order_id: uuid.UUID) -> list[Payment]:
        models = (
            self._session.query(PaymentModel)
            .filter(PaymentModel.order_id == str(order_id))
            .order_by(PaymentModel.created_at)
            .all()
        )
        return [_payment_to_entity(m) for m in models]
