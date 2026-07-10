"""Оплата картами РФ / СБП через ЮKassa.

ЗАГЛУШКА с реальным интерфейсом. Пока YOOKASSA_ENABLED=false, провайдер
сообщает, что способ недоступен. После регистрации в ЮKassa и заполнения
ключей (см. docs/SETUP_OWNER.md) метод create_invoice вернёт ссылку на оплату,
а подтверждение придёт через webhook /api/payments/yookassa/webhook.

Боевой код вызова API ЮKassa помечен TODO — он включится автоматически,
когда появятся реальные ключи. Логика заказа от этого не меняется.
"""
from __future__ import annotations

from app.config import get_settings
from app.db.models import Order, Payment
from app.payments.base import Invoice, PaymentProvider


class YookassaNotConfigured(Exception):
    """ЮKassa не подключена владельцем."""


class YookassaPaymentProvider(PaymentProvider):
    method = "card"

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def enabled(self) -> bool:
        return (
            self.settings.yookassa_enabled
            and bool(self.settings.yookassa_shop_id)
            and bool(self.settings.yookassa_secret_key)
        )

    async def create_invoice(self, order: Order, payment: Payment) -> Invoice:
        if not self.enabled:
            raise YookassaNotConfigured(
                "Оплата картой/СБП пока недоступна — провайдер не подключён."
            )
        # TODO(owner): реальный вызов ЮKassa.
        # from yookassa import Configuration, Payment as YkPayment
        # Configuration.account_id = self.settings.yookassa_shop_id
        # Configuration.secret_key = self.settings.yookassa_secret_key
        # yk = YkPayment.create({
        #     "amount": {"value": f"{order.price_display:.2f}", "currency": "RUB"},
        #     "confirmation": {"type": "redirect", "return_url": self.settings.miniapp_url},
        #     "capture": True,
        #     "description": f"Заказ #{order.id}",
        #     "metadata": {"order_id": order.id},
        # })
        # return Invoice(method=self.method, payment_url=yk.confirmation.confirmation_url,
        #                external_id=yk.id)
        raise YookassaNotConfigured("Реальная интеграция ЮKassa ещё не активирована.")

    async def check_payment(self, order: Order, payment: Payment) -> bool:
        if not self.enabled:
            return False
        # TODO(owner): обычно подтверждение приходит через webhook;
        # здесь можно дополнительно запросить статус по payment.external_id.
        return payment.status.value == "confirmed"
