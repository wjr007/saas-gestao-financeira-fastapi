"""Testes de domínio — invariantes das entidades (specs/05-testes.md)."""

import uuid

import pytest

from src.domain.entities import Order, OrderItem, Payment, PaymentMethod, Product
from src.domain.errors import DomainError


def test_product_requires_positive_price():
    with pytest.raises(DomainError):
        Product(name="X", price_cents=0, stock=1)
    with pytest.raises(DomainError):
        Product(name="X", price_cents=-10, stock=1)


def test_product_stock_never_negative():
    with pytest.raises(DomainError):
        Product(name="X", price_cents=100, stock=-1)
    product = Product(name="X", price_cents=100, stock=1)
    with pytest.raises(DomainError):
        product.decrease_stock(2)
    assert product.stock == 1  # estoque intacto após a falha


def test_order_requires_at_least_one_item():
    with pytest.raises(DomainError):
        Order(items=[])


def test_order_item_requires_positive_quantity_and_price():
    with pytest.raises(DomainError):
        OrderItem(product_id=uuid.uuid4(), quantity=0, unit_price_cents=100)
    with pytest.raises(DomainError):
        OrderItem(product_id=uuid.uuid4(), quantity=1, unit_price_cents=0)


def test_order_total_is_derived():
    order = Order(
        items=[
            OrderItem(product_id=uuid.uuid4(), quantity=2, unit_price_cents=4990),
            OrderItem(product_id=uuid.uuid4(), quantity=1, unit_price_cents=2990),
        ]
    )
    assert order.total_cents == 2 * 4990 + 2990


def test_order_state_machine():
    order = Order(
        items=[OrderItem(product_id=uuid.uuid4(), quantity=1, unit_price_cents=100)]
    )
    order.mark_paid()
    assert order.status.value == "paid"
    with pytest.raises(DomainError):
        order.cancel()  # pedido pago não pode ser cancelado


def test_payment_state_machine():
    payment = Payment(order_id=uuid.uuid4(), amount_cents=100, method=PaymentMethod.PIX)
    payment.approve()
    assert payment.status.value == "approved"
    with pytest.raises(DomainError):
        payment.approve()  # aprovar duas vezes é inválido
    with pytest.raises(DomainError):
        payment.decline()
    payment.refund()
    assert payment.status.value == "refunded"
