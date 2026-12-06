"""Schemas Pydantic — contratos de request/response da API
(specs/04-api.md). Validação de borda (RNF-04): tipos e limites são
verificados aqui; dados inválidos retornam 422 automaticamente.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from src.domain.entities import PaymentMethod


class ErrorResponse(BaseModel):
    detail: str
    code: str


class HealthResponse(BaseModel):
    status: str = "ok"


class DbHealthResponse(BaseModel):
    status: str = "ok"
    database: str


# ------------------------------------------------------------------ produto
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1)
    description: str | None = None
    price_cents: int = Field(..., gt=0)
    stock: int = Field(default=0, ge=0)


class ProductResponse(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    price_cents: int
    stock: int
    active: bool
    created_at: datetime


# ------------------------------------------------------------------- pedido
class OrderItemCreate(BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(..., gt=0)


class OrderCreate(BaseModel):
    items: list[OrderItemCreate] = Field(..., min_length=1)


class OrderItemResponse(BaseModel):
    product_id: uuid.UUID
    quantity: int
    unit_price_cents: int


class OrderResponse(BaseModel):
    id: uuid.UUID
    status: str
    total_cents: int
    items: list[OrderItemResponse]
    created_at: datetime


# --------------------------------------------------------------- pagamento
class PaymentCreate(BaseModel):
    amount_cents: int = Field(..., gt=0)
    method: PaymentMethod


class PaymentResponse(BaseModel):
    id: uuid.UUID
    order_id: uuid.UUID
    amount_cents: int
    method: PaymentMethod
    status: str
    created_at: datetime
