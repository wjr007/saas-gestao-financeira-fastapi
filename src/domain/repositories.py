"""Interfaces de repositório — portas de saída do domínio
(specs/03-modelo-dominio.md §3.5).

Os casos de uso dependem só destas interfaces (RNF-02). A implementação
SQLAlchemy vive em src/infrastructure/repositories_sqlalchemy.py; os
testes usam fakes em memória.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod

from src.domain.entities import Order, Payment, Product


class ProductRepository(ABC):
    @abstractmethod
    def save(self, product: Product) -> Product: ...

    @abstractmethod
    def get_by_id(self, product_id: uuid.UUID) -> Product | None: ...

    @abstractmethod
    def list_all(self) -> list[Product]: ...


class OrderRepository(ABC):
    @abstractmethod
    def save(self, order: Order) -> Order: ...

    @abstractmethod
    def get_by_id(self, order_id: uuid.UUID) -> Order | None: ...

    @abstractmethod
    def list_all(self) -> list[Order]: ...


class PaymentRepository(ABC):
    @abstractmethod
    def save(self, payment: Payment) -> Payment: ...

    @abstractmethod
    def get_by_id(self, payment_id: uuid.UUID) -> Payment | None: ...

    @abstractmethod
    def list_by_order(self, order_id: uuid.UUID) -> list[Payment]: ...
