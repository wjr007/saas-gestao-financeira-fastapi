"""DTOs de entrada dos casos de uso (application).

Objetos simples de transporte — sem validação de framework aqui; a
validação de borda é feita pelos schemas Pydantic da camada de
interface, e as invariantes, pelas entidades.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from src.domain.entities import PaymentMethod


@dataclass
class CreateProductInput:
    name: str
    description: str | None = None
    price_cents: int = 0
    stock: int = 0


@dataclass
class CreateOrderItemInput:
    product_id: uuid.UUID
    quantity: int


@dataclass
class CreateOrderInput:
    items: list[CreateOrderItemInput]


@dataclass
class CreatePaymentInput:
    order_id: uuid.UUID
    amount_cents: int
    method: PaymentMethod
