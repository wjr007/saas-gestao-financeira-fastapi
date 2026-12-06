"""Dependências do FastAPI — injeção de dependências (RNF-09).

Cada request recebe uma sessão própria (`get_db`) e os repositórios e
casos de uso são montados com ela. É aqui que a inversão de dependência
acontece: a interface conhece a infraestrutura, mas o domínio e os casos
de uso não conhecem nenhuma das duas.
"""

from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy.orm import Session

from src.application.use_cases import (
    ApprovePaymentUseCase,
    CancelOrderUseCase,
    CreateOrderUseCase,
    CreatePaymentUseCase,
    CreateProductUseCase,
    DeclinePaymentUseCase,
    GetOrderUseCase,
    GetProductUseCase,
    ListOrdersUseCase,
    ListPaymentsUseCase,
    ListProductsUseCase,
    RefundPaymentUseCase,
)
from src.infrastructure.database.session import SessionLocal
from src.infrastructure.repositories_sqlalchemy import (
    OrderRepositorySQLAlchemy,
    PaymentRepositorySQLAlchemy,
    ProductRepositorySQLAlchemy,
)


def get_db() -> Iterator[Session]:
    """Uma sessão por request, fechada ao fim do request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_product_repos(db: Session) -> ProductRepositorySQLAlchemy:
    return ProductRepositorySQLAlchemy(db)


def get_order_repos(db: Session) -> OrderRepositorySQLAlchemy:
    return OrderRepositorySQLAlchemy(db)


def get_payment_repos(db: Session) -> PaymentRepositorySQLAlchemy:
    return PaymentRepositorySQLAlchemy(db)


# Fábricas de casos de uso (uma por caso de uso, para os routers).
def create_product_uc(db: Session) -> CreateProductUseCase:
    return CreateProductUseCase(get_product_repos(db))


def list_products_uc(db: Session) -> ListProductsUseCase:
    return ListProductsUseCase(get_product_repos(db))


def get_product_uc(db: Session) -> GetProductUseCase:
    return GetProductUseCase(get_product_repos(db))


def create_order_uc(db: Session) -> CreateOrderUseCase:
    return CreateOrderUseCase(get_product_repos(db), get_order_repos(db))


def list_orders_uc(db: Session) -> ListOrdersUseCase:
    return ListOrdersUseCase(get_order_repos(db))


def get_order_uc(db: Session) -> GetOrderUseCase:
    return GetOrderUseCase(get_order_repos(db))


def cancel_order_uc(db: Session) -> CancelOrderUseCase:
    return CancelOrderUseCase(get_product_repos(db), get_order_repos(db))


def create_payment_uc(db: Session) -> CreatePaymentUseCase:
    return CreatePaymentUseCase(get_order_repos(db), get_payment_repos(db))


def list_payments_uc(db: Session) -> ListPaymentsUseCase:
    return ListPaymentsUseCase(get_order_repos(db), get_payment_repos(db))


def approve_payment_uc(db: Session) -> ApprovePaymentUseCase:
    return ApprovePaymentUseCase(get_order_repos(db), get_payment_repos(db))


def decline_payment_uc(db: Session) -> DeclinePaymentUseCase:
    return DeclinePaymentUseCase(get_payment_repos(db))


def refund_payment_uc(db: Session) -> RefundPaymentUseCase:
    return RefundPaymentUseCase(get_order_repos(db), get_payment_repos(db))
