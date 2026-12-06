"""Rotas da API — contratos em specs/04-api.md.

Os routers só fazem: validar a entrada (schemas), chamar o caso de uso
e converter a entidade em schema de resposta. Nenhuma regra de negócio
vive aqui.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from src.application.dtos import (
    CreateOrderInput,
    CreateOrderItemInput,
    CreatePaymentInput,
    CreateProductInput,
)
from src.config import settings
from src.infrastructure.database.session import check_connection, get_db
from src.interface.api import dependencies as deps
from src.interface.api.schemas import (
    DbHealthResponse,
    HealthResponse,
    OrderCreate,
    OrderItemResponse,
    OrderResponse,
    PaymentCreate,
    PaymentResponse,
    ProductCreate,
    ProductResponse,
)

router = APIRouter()


def _product_response(product) -> ProductResponse:
    return ProductResponse(
        id=product.id,
        name=product.name,
        description=product.description,
        price_cents=product.price_cents,
        stock=product.stock,
        active=product.active,
        created_at=product.created_at,
    )


def _order_response(order) -> OrderResponse:
    return OrderResponse(
        id=order.id,
        status=order.status.value,
        total_cents=order.total_cents,
        items=[
            OrderItemResponse(
                product_id=item.product_id,
                quantity=item.quantity,
                unit_price_cents=item.unit_price_cents,
            )
            for item in order.items
        ],
        created_at=order.created_at,
    )


def _payment_response(payment) -> PaymentResponse:
    return PaymentResponse(
        id=payment.id,
        order_id=payment.order_id,
        amount_cents=payment.amount_cents,
        method=payment.method,
        status=payment.status.value,
        created_at=payment.created_at,
    )


# --------------------------------------------------------------------- saúde
@router.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    """RF-12 — saúde da API (não depende do banco)."""
    return HealthResponse(status="ok")


@router.get("/db", response_model=DbHealthResponse, tags=["health"])
def db_health() -> DbHealthResponse | JSONResponse:
    """RF-13 — healthcheck do banco (SELECT 1)."""
    if check_connection():
        return DbHealthResponse(status="ok", database=settings.database_dialect)
    return JSONResponse(
        status_code=503,
        content={"detail": "Banco de dados indisponível", "code": "DB_UNAVAILABLE"},
    )


# ------------------------------------------------------------------ produtos
@router.post(
    "/products", response_model=ProductResponse, status_code=201, tags=["products"]
)
def create_product(
    payload: ProductCreate, db: Session = Depends(get_db)
) -> ProductResponse:
    product = deps.create_product_uc(db).execute(
        CreateProductInput(
            name=payload.name,
            description=payload.description,
            price_cents=payload.price_cents,
            stock=payload.stock,
        )
    )
    return _product_response(product)


@router.get("/products", response_model=list[ProductResponse], tags=["products"])
def list_products(db: Session = Depends(get_db)) -> list[ProductResponse]:
    return [_product_response(p) for p in deps.list_products_uc(db).execute()]


@router.get(
    "/products/{product_id}",
    response_model=ProductResponse,
    tags=["products"],
)
def get_product(
    product_id: uuid.UUID, db: Session = Depends(get_db)
) -> ProductResponse:
    return _product_response(deps.get_product_uc(db).execute(product_id))


# ------------------------------------------------------------------- pedidos
@router.post("/orders", response_model=OrderResponse, status_code=201, tags=["orders"])
def create_order(payload: OrderCreate, db: Session = Depends(get_db)) -> OrderResponse:
    order = deps.create_order_uc(db).execute(
        CreateOrderInput(
            items=[
                CreateOrderItemInput(product_id=i.product_id, quantity=i.quantity)
                for i in payload.items
            ]
        )
    )
    return _order_response(order)


@router.get("/orders", response_model=list[OrderResponse], tags=["orders"])
def list_orders(db: Session = Depends(get_db)) -> list[OrderResponse]:
    return [_order_response(o) for o in deps.list_orders_uc(db).execute()]


@router.get("/orders/{order_id}", response_model=OrderResponse, tags=["orders"])
def get_order(order_id: uuid.UUID, db: Session = Depends(get_db)) -> OrderResponse:
    return _order_response(deps.get_order_uc(db).execute(order_id))


@router.post(
    "/orders/{order_id}/cancel", response_model=OrderResponse, tags=["orders"]
)
def cancel_order(order_id: uuid.UUID, db: Session = Depends(get_db)) -> OrderResponse:
    return _order_response(deps.cancel_order_uc(db).execute(order_id))


# --------------------------------------------------------------- pagamentos
@router.post(
    "/orders/{order_id}/payments",
    response_model=PaymentResponse,
    status_code=201,
    tags=["payments"],
)
def create_payment(
    order_id: uuid.UUID, payload: PaymentCreate, db: Session = Depends(get_db)
) -> PaymentResponse:
    payment = deps.create_payment_uc(db).execute(
        CreatePaymentInput(
            order_id=order_id,
            amount_cents=payload.amount_cents,
            method=payload.method,
        )
    )
    return _payment_response(payment)


@router.get(
    "/orders/{order_id}/payments",
    response_model=list[PaymentResponse],
    tags=["payments"],
)
def list_payments(
    order_id: uuid.UUID, db: Session = Depends(get_db)
) -> list[PaymentResponse]:
    return [
        _payment_response(p) for p in deps.list_payments_uc(db).execute(order_id)
    ]


def _payment_action(
    payment_id: uuid.UUID,
    db: Session,
    action: Callable,
) -> PaymentResponse:
    return _payment_response(action(db).execute(payment_id))


@router.post(
    "/payments/{payment_id}/approve",
    response_model=PaymentResponse,
    tags=["payments"],
)
def approve_payment(
    payment_id: uuid.UUID, db: Session = Depends(get_db)
) -> PaymentResponse:
    return _payment_action(payment_id, db, deps.approve_payment_uc)


@router.post(
    "/payments/{payment_id}/decline",
    response_model=PaymentResponse,
    tags=["payments"],
)
def decline_payment(
    payment_id: uuid.UUID, db: Session = Depends(get_db)
) -> PaymentResponse:
    return _payment_action(payment_id, db, deps.decline_payment_uc)


@router.post(
    "/payments/{payment_id}/refund",
    response_model=PaymentResponse,
    tags=["payments"],
)
def refund_payment(
    payment_id: uuid.UUID, db: Session = Depends(get_db)
) -> PaymentResponse:
    return _payment_action(payment_id, db, deps.refund_payment_uc)
