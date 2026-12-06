"""Entidades do domínio (specs/03-modelo-dominio.md).

Python puro: esta camada não importa FastAPI, SQLAlchemy nem Pydantic
(RNF-01). As invariantes são garantidas no construtor (__post_init__),
para que nenhum código consiga criar um estado inválido.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import Enum

from src.domain.errors import DomainError


def _now() -> datetime:
    return datetime.now(UTC)


class OrderStatus(str, Enum):
    CREATED = "created"
    PAID = "paid"
    CANCELLED = "cancelled"


class PaymentMethod(str, Enum):
    PIX = "pix"
    CREDIT_CARD = "credit_card"
    BOLETO = "boleto"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DECLINED = "declined"
    REFUNDED = "refunded"


@dataclass
class Product:
    """Produto do catálogo (RF-01)."""

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    name: str = ""
    description: str | None = None
    price_cents: int = 0
    stock: int = 0
    active: bool = True
    created_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise DomainError("Nome do produto é obrigatório")
        if self.price_cents <= 0:  # INV-01
            raise DomainError("price_cents deve ser maior que zero")
        if self.stock < 0:  # INV-02
            raise DomainError("stock não pode ser negativo")

    def decrease_stock(self, quantity: int) -> None:
        if quantity <= 0:
            raise DomainError("Quantidade deve ser maior que zero")
        if self.stock < quantity:
            raise DomainError(
                f"Estoque insuficiente para o produto '{self.name}'"
            )
        self.stock -= quantity

    def increase_stock(self, quantity: int) -> None:
        if quantity <= 0:
            raise DomainError("Quantidade deve ser maior que zero")
        self.stock += quantity


@dataclass
class OrderItem:
    """Item do pedido — value object com snapshot de preço (RF-05)."""

    product_id: uuid.UUID
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if self.quantity <= 0:  # INV-04
            raise DomainError("quantity deve ser maior que zero")
        if self.unit_price_cents <= 0:  # INV-04
            raise DomainError("unit_price_cents deve ser maior que zero")

    @property
    def subtotal_cents(self) -> int:
        return self.quantity * self.unit_price_cents


@dataclass
class Order:
    """Pedido (RF-04 a RF-07)."""

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    items: list[OrderItem] = field(default_factory=list)
    status: OrderStatus = OrderStatus.CREATED
    created_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if not self.items:  # INV-03
            raise DomainError("Pedido precisa de ao menos um item")

    @property
    def total_cents(self) -> int:
        # RN-02: total derivado, nunca informado pelo cliente.
        return sum(item.subtotal_cents for item in self.items)

    def cancel(self) -> None:
        if self.status is not OrderStatus.CREATED:
            raise DomainError("Só pedidos com status 'created' podem ser cancelados")
        self.status = OrderStatus.CANCELLED

    def mark_paid(self) -> None:
        if self.status is not OrderStatus.CREATED:
            raise DomainError("Só pedidos com status 'created' podem ser pagos")
        self.status = OrderStatus.PAID

    def reopen(self) -> None:
        """Volta um pedido pago para 'created' (estorno, RN-07)."""
        if self.status is not OrderStatus.PAID:
            raise DomainError("Só pedidos com status 'paid' podem voltar para 'created'")
        self.status = OrderStatus.CREATED


@dataclass
class Payment:
    """Pagamento de um pedido (RF-08 a RF-11)."""

    id: uuid.UUID = field(default_factory=uuid.uuid4)
    order_id: uuid.UUID = field(default_factory=uuid.uuid4)
    amount_cents: int = 0
    method: PaymentMethod = PaymentMethod.PIX
    status: PaymentStatus = PaymentStatus.PENDING
    created_at: datetime = field(default_factory=_now)

    def __post_init__(self) -> None:
        if self.amount_cents <= 0:
            raise DomainError("amount_cents deve ser maior que zero")

    def approve(self) -> None:
        if self.status is not PaymentStatus.PENDING:
            raise DomainError("Só pagamentos com status 'pending' podem ser aprovados")
        self.status = PaymentStatus.APPROVED

    def decline(self) -> None:
        if self.status is not PaymentStatus.PENDING:
            raise DomainError("Só pagamentos com status 'pending' podem ser recusados")
        self.status = PaymentStatus.DECLINED

    def refund(self) -> None:
        if self.status is not PaymentStatus.APPROVED:
            raise DomainError("Só pagamentos com status 'approved' podem ser estornados")
        self.status = PaymentStatus.REFUNDED
