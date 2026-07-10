"""Единый интерфейс платёжного провайдера.

Любой способ оплаты (TON, ЮKassa) реализует этот контракт, поэтому
бизнес-логика заказа не зависит от конкретного провайдера.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.db.models import Order, Payment


@dataclass
class Invoice:
    """Данные для оплаты, отдаваемые клиенту."""

    method: str
    # Для TON: адрес кошелька, точная сумма и комментарий.
    pay_to: str | None = None
    amount_ton: float | None = None
    comment: str | None = None
    ton_deeplink: str | None = None  # ton://transfer/... для кнопки «Открыть кошелёк»
    # Для карт: ссылка на платёжную страницу.
    payment_url: str | None = None
    # Произвольные данные провайдера.
    external_id: str | None = None


class PaymentProvider(ABC):
    method: str

    @abstractmethod
    async def create_invoice(self, order: Order, payment: Payment) -> Invoice:
        """Создать счёт на оплату и вернуть данные для клиента."""

    @abstractmethod
    async def check_payment(self, order: Order, payment: Payment) -> bool:
        """Проверить, оплачен ли счёт. True — оплата подтверждена."""
