"""Testes de casos de uso com repositórios em memória (specs/05-testes.md).

Provam que a lógica não depende do SQLite (RNF-02).
"""

import pytest

from src.application.dtos import (
    CreateOrderInput,
    CreateOrderItemInput,
    CreatePaymentInput,
    CreateProductInput,
)
from src.application.use_cases import (
    ApprovePaymentUseCase,
    CancelOrderUseCase,
    CreateOrderUseCase,
    CreatePaymentUseCase,
    CreateProductUseCase,
    DeclinePaymentUseCase,
    RefundPaymentUseCase,
)
from src.domain.entities import PaymentMethod
from src.domain.errors import DomainError, NotFoundError
from tests.conftest import make_product


def _seed_product(products_repo, **kwargs):
    product = make_product(**kwargs)
    return products_repo.save(product)


def _create_order(products_repo, orders_repo, product, quantity=2):
    return CreateOrderUseCase(products_repo, orders_repo).execute(
        CreateOrderInput(
            items=[CreateOrderItemInput(product_id=product.id, quantity=quantity)]
        )
    )


# ------------------------------------------------------------------ produtos
def test_create_product(products_repo):
    product = CreateProductUseCase(products_repo).execute(
        CreateProductInput(name="Plano Pro", price_cents=4990, stock=5)
    )
    assert product.id is not None
    assert product.price_cents == 4990
    assert products_repo.get_by_id(product.id) is product


# ------------------------------------------------------------------- pedidos
def test_create_order_total(products_repo, orders_repo):
    product = _seed_product(products_repo, price_cents=4990, stock=10)
    order = _create_order(products_repo, orders_repo, product, quantity=2)
    assert order.total_cents == 2 * 4990
    assert order.status.value == "created"


def test_create_order_price_snapshot(products_repo, orders_repo):
    product = _seed_product(products_repo, price_cents=4990, stock=10)
    order = _create_order(products_repo, orders_repo, product, quantity=1)
    # RF-05: mudar o preço depois não altera o pedido já criado.
    product.price_cents = 9990
    products_repo.save(product)
    assert order.items[0].unit_price_cents == 4990
    assert order.total_cents == 4990


def test_create_order_decreases_stock(products_repo, orders_repo):
    product = _seed_product(products_repo, stock=10)
    _create_order(products_repo, orders_repo, product, quantity=3)
    assert products_repo.get_by_id(product.id).stock == 7


def test_create_order_insufficient_stock(products_repo, orders_repo):
    product = _seed_product(products_repo, stock=1)
    with pytest.raises(DomainError):
        _create_order(products_repo, orders_repo, product, quantity=2)
    # RF-06: nenhum pedido criado e nenhum estoque baixado.
    assert orders_repo.list_all() == []
    assert products_repo.get_by_id(product.id).stock == 1


def test_create_order_unknown_product(products_repo, orders_repo):
    import uuid

    with pytest.raises(NotFoundError):
        CreateOrderUseCase(products_repo, orders_repo).execute(
            CreateOrderInput(
                items=[CreateOrderItemInput(product_id=uuid.uuid4(), quantity=1)]
            )
        )


def test_cancel_order_restores_stock(products_repo, orders_repo):
    product = _seed_product(products_repo, stock=10)
    order = _create_order(products_repo, orders_repo, product, quantity=3)
    cancelled = CancelOrderUseCase(products_repo, orders_repo).execute(order.id)
    assert cancelled.status.value == "cancelled"
    assert products_repo.get_by_id(product.id).stock == 10
    with pytest.raises(DomainError):
        CancelOrderUseCase(products_repo, orders_repo).execute(order.id)


# --------------------------------------------------------------- pagamentos
def _create_payment(orders_repo, payments_repo, order, amount=None, method=PaymentMethod.PIX):
    return CreatePaymentUseCase(orders_repo, payments_repo).execute(
        CreatePaymentInput(
            order_id=order.id,
            amount_cents=amount if amount is not None else order.total_cents,
            method=method,
        )
    )


def test_create_payment_pending(products_repo, orders_repo, payments_repo):
    product = _seed_product(products_repo)
    order = _create_order(products_repo, orders_repo, product, quantity=1)
    payment = _create_payment(orders_repo, payments_repo, order)
    assert payment.status.value == "pending"
    assert payment.amount_cents == order.total_cents


def test_create_payment_wrong_amount(products_repo, orders_repo, payments_repo):
    product = _seed_product(products_repo)
    order = _create_order(products_repo, orders_repo, product, quantity=1)
    with pytest.raises(DomainError):
        _create_payment(orders_repo, payments_repo, order, amount=order.total_cents - 1)
    assert payments_repo.list_by_order(order.id) == []


def test_approve_payment_marks_order_paid(products_repo, orders_repo, payments_repo):
    product = _seed_product(products_repo)
    order = _create_order(products_repo, orders_repo, product, quantity=1)
    payment = _create_payment(orders_repo, payments_repo, order)
    approved = ApprovePaymentUseCase(orders_repo, payments_repo).execute(payment.id)
    assert approved.status.value == "approved"
    assert orders_repo.get_by_id(order.id).status.value == "paid"
    with pytest.raises(DomainError):
        ApprovePaymentUseCase(orders_repo, payments_repo).execute(payment.id)


def test_decline_and_refund_payment(products_repo, orders_repo, payments_repo):
    product = _seed_product(products_repo)
    order = _create_order(products_repo, orders_repo, product, quantity=1)
    payment = _create_payment(orders_repo, payments_repo, order)
    declined = DeclinePaymentUseCase(payments_repo).execute(payment.id)
    assert declined.status.value == "declined"
    with pytest.raises(DomainError):
        RefundPaymentUseCase(orders_repo, payments_repo).execute(payment.id)

    payment2 = _create_payment(orders_repo, payments_repo, order)
    ApprovePaymentUseCase(orders_repo, payments_repo).execute(payment2.id)
    refunded = RefundPaymentUseCase(orders_repo, payments_repo).execute(payment2.id)
    assert refunded.status.value == "refunded"
    # RN-07: o pedido volta para 'created'.
    assert orders_repo.get_by_id(order.id).status.value == "created"


def test_pay_cancelled_order(products_repo, orders_repo, payments_repo):
    product = _seed_product(products_repo)
    order = _create_order(products_repo, orders_repo, product, quantity=1)
    CancelOrderUseCase(products_repo, orders_repo).execute(order.id)
    with pytest.raises(DomainError):
        _create_payment(orders_repo, payments_repo, order)
