"""Тесты сопоставления входящих TON-платежей."""
from __future__ import annotations

import pytest

from app.db.models import Order, OrderStatus, Payment, PaymentMethod, ProductType
from app.payments.ton import TonPaymentProvider, build_ton_deeplink


def _order_payment(amount: float, comment: str):
    order = Order(
        id=1,
        user_id=1,
        product_type=ProductType.STARS,
        quantity=100,
        recipient_username="ivan",
        price_ton=amount,
        status=OrderStatus.PENDING,
    )
    payment = Payment(
        order_id=1,
        method=PaymentMethod.TON,
        amount_ton=amount,
        comment=comment,
    )
    return order, payment


@pytest.mark.asyncio
async def test_matches_exact_payment(monkeypatch):
    order, payment = _order_payment(1.5, "order-1")
    provider = TonPaymentProvider()

    async def fake_fetch(_addr):
        return [{"comment": "order-1", "amount_ton": 1.5, "hash": "abc"}]

    monkeypatch.setattr(provider, "_fetch_incoming", fake_fetch)
    assert await provider.check_payment(order, payment) is True
    assert payment.tx_hash == "abc"


@pytest.mark.asyncio
async def test_rejects_wrong_comment(monkeypatch):
    order, payment = _order_payment(1.5, "order-1")
    provider = TonPaymentProvider()

    async def fake_fetch(_addr):
        return [{"comment": "order-2", "amount_ton": 1.5, "hash": "abc"}]

    monkeypatch.setattr(provider, "_fetch_incoming", fake_fetch)
    assert await provider.check_payment(order, payment) is False


@pytest.mark.asyncio
async def test_rejects_underpayment(monkeypatch):
    order, payment = _order_payment(1.5, "order-1")
    provider = TonPaymentProvider()

    async def fake_fetch(_addr):
        return [{"comment": "order-1", "amount_ton": 1.0, "hash": "abc"}]

    monkeypatch.setattr(provider, "_fetch_incoming", fake_fetch)
    assert await provider.check_payment(order, payment) is False


def test_deeplink_format():
    link = build_ton_deeplink("EQabc", 1.5, "order-1")
    assert link.startswith("ton://transfer/EQabc")
    assert "amount=1500000000" in link
    assert "text=order-1" in link
