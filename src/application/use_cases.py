"""Casos de uso (application).

Orquestram o domínio e as portas de saída. Não conhecem FastAPI,
SQLAlchemy nem SQLite (RNF-01, RNF-02): recebem repositórios por
injeção e trabalham só com entidades.

Regras aplicadas aqui: RN-01 a RN-08 (ver docs/regras.md).
"""

from __future__ import annotations

import uuid

from src.application.dtos import (
    CreateOrderInput,
    CreatePaymentInput,
    CreateProductInput,
)
from src.domain.entities import (
    Order,
    OrderItem,
    Payment,
    Product,
)
from src.domain.errors import DomainError, NotFoundError
from src.domain.repositories import (
    OrderRepository,
    PaymentRepository,
    ProductRepository,
)


# ---------------------------------------------------------------- produtos
class CreateProductUseCase:
    """RF-01 — cadastrar produto."""

    def __init__(self, products: ProductRepository) -> None:
        self._products = products

    def execute(self, data: CreateProductInput) -> Product:
        product = Product(
            name=data.name,
            description=data.description,
            price_cents=data.price_cents,
            stock=data.stock,
        )
        return self._products.save(product)


class ListProductsUseCase:
    """RF-02 — listar produtos."""

    def __init__(self, products: ProductRepository) -> None:
        self._products = products

    def execute(self) -> list[Product]:
        return self._products.list_all()


class GetProductUseCase:
    """RF-03 — consultar produto por id."""

    def __init__(self, products: ProductRepository) -> None:
        self._products = products

    def execute(self, product_id: uuid.UUID) -> Product:
        product = self._products.get_by_id(product_id)
        if product is None:
            raise NotFoundError("Produto não encontrado")
        return product


# ------------------------------------------------------------------ pedidos
class CreateOrderUseCase:
    """RF-04, RF-05, RF-06 — criar pedido com snapshot de preço e baixa
    de estoque atômica (RN-04: valida tudo antes de baixar qualquer
    estoque)."""

    def __init__(self, products: ProductRepository, orders: OrderRepository) -> None:
        self._products = products
        self._orders = orders

    def execute(self, data: CreateOrderInput) -> Order:
        if not data.items:
            raise DomainError("Pedido precisa de ao menos um item")

        # 1. Resolve e valida todos os itens antes de tocar no estoque.
        resolved: list[tuple[Product, int]] = []
        for item in data.items:
            product = self._products.get_by_id(item.product_id)
            if product is None:
                raise NotFoundError(
                    f"Produto não encontrado: {item.product_id}"
                )
            if not product.active:  # RN-01
                raise DomainError(f"Produto inativo: '{product.name}'")
            if product.stock < item.quantity:  # RN-04
                raise DomainError(
                    f"Estoque insuficiente para o produto '{product.name}'"
                )
            resolved.append((product, item.quantity))

        # 2. Baixa o estoque (só chega aqui se tudo foi validado).
        order_items = [
            OrderItem(
                product_id=product.id,
                quantity=quantity,
                unit_price_cents=product.price_cents,  # RF-05: snapshot
            )
            for product, quantity in resolved
        ]
        for product, quantity in resolved:
            product.decrease_stock(quantity)
            self._products.save(product)

        order = Order(items=order_items)
        return self._orders.save(order)


class ListOrdersUseCase:
    def __init__(self, orders: OrderRepository) -> None:
        self._orders = orders

    def execute(self) -> list[Order]:
        return self._orders.list_all()


class GetOrderUseCase:
    def __init__(self, orders: OrderRepository) -> None:
        self._orders = orders

    def execute(self, order_id: uuid.UUID) -> Order:
        order = self._orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Pedido não encontrado")
        return order


class CancelOrderUseCase:
    """RF-07 — cancelar pedido e devolver o estoque (RN-08)."""

    def __init__(self, products: ProductRepository, orders: OrderRepository) -> None:
        self._products = products
        self._orders = orders

    def execute(self, order_id: uuid.UUID) -> Order:
        order = self._orders.get_by_id(order_id)
        if order is None:
            raise NotFoundError("Pedido não encontrado")
        order.cancel()
        for item in order.items:
            product = self._products.get_by_id(item.product_id)
            if product is not None:
                product.increase_stock(item.quantity)
                self._products.save(product)
        return self._orders.save(order)


# --------------------------------------------------------------- pagamentos
class CreatePaymentUseCase:
    """RF-08, RF-09 — registrar pagamento; valor deve ser exatamente o
    total do pedido (INV-05) e o pedido deve estar 'created' (RN-05)."""

    def __init__(self, orders: OrderRepository, payments: PaymentRepository) -> None:
        self._orders = orders
        self._payments = payments

    def execute(self, data: CreatePaymentInput) -> Payment:
        order = self._orders.get_by_id(data.order_id)
        if order is None:
            raise NotFoundError("Pedido não encontrado")
        if order.status.value != "created":
            raise DomainError(
                "Só é possível pagar pedidos com status 'created'"
            )
        if data.amount_cents != order.total_cents:
            raise DomainError(
                "amount_cents deve ser exatamente o total do pedido "
                f"({order.total_cents} centavos)"
            )
        payment = Payment(
            order_id=order.id,
            amount_cents=data.amount_cents,
            method=data.method,
        )
        return self._payments.save(payment)


class ListPaymentsUseCase:
    def __init__(self, orders: OrderRepository, payments: PaymentRepository) -> None:
        self._orders = orders
        self._payments = payments

    def execute(self, order_id: uuid.UUID) -> list[Payment]:
        if self._orders.get_by_id(order_id) is None:
            raise NotFoundError("Pedido não encontrado")
        return self._payments.list_by_order(order_id)


class ApprovePaymentUseCase:
    """RF-10 — aprovar pagamento marca o pedido como pago (RN-06)."""

    def __init__(self, orders: OrderRepository, payments: PaymentRepository) -> None:
        self._orders = orders
        self._payments = payments

    def execute(self, payment_id: uuid.UUID) -> Payment:
        payment = self._payments.get_by_id(payment_id)
        if payment is None:
            raise NotFoundError("Pagamento não encontrado")
        payment.approve()
        order = self._orders.get_by_id(payment.order_id)
        if order is None:
            raise NotFoundError("Pedido não encontrado")
        order.mark_paid()
        self._orders.save(order)
        return self._payments.save(payment)


class DeclinePaymentUseCase:
    """RF-11 — recusar pagamento."""

    def __init__(self, payments: PaymentRepository) -> None:
        self._payments = payments

    def execute(self, payment_id: uuid.UUID) -> Payment:
        payment = self._payments.get_by_id(payment_id)
        if payment is None:
            raise NotFoundError("Pagamento não encontrado")
        payment.decline()
        return self._payments.save(payment)


class RefundPaymentUseCase:
    """RF-11 — estornar pagamento aprovado; o pedido volta a 'created'
    (RN-07)."""

    def __init__(self, orders: OrderRepository, payments: PaymentRepository) -> None:
        self._orders = orders
        self._payments = payments

    def execute(self, payment_id: uuid.UUID) -> Payment:
        payment = self._payments.get_by_id(payment_id)
        if payment is None:
            raise NotFoundError("Pagamento não encontrado")
        payment.refund()
        order = self._orders.get_by_id(payment.order_id)
        if order is None:
            raise NotFoundError("Pedido não encontrado")
        order.reopen()
        self._orders.save(order)
        return self._payments.save(payment)
