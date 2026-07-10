"""Фоновый наблюдатель: проверяет ожидающие TON-платежи и истёкшие заказы."""
from __future__ import annotations

import asyncio

from sqlalchemy import select

from app.db.models import (
    Order,
    OrderStatus,
    Payment,
    PaymentMethod,
    PaymentStatus,
    utcnow,
)
from app.db.session import SessionLocal
from app.payments.ton import TonPaymentProvider
from app.services import delivery as delivery_service
from app.services import notify
from app.services import orders as orders_service

POLL_INTERVAL = 20  # сек


async def _process_waiting_ton() -> None:
    async with SessionLocal() as session:
        result = await session.execute(
            select(Payment).where(
                Payment.status == PaymentStatus.WAITING,
                Payment.method == PaymentMethod.TON,
            )
        )
        payments = list(result.scalars())
        if not payments:
            return
        provider = TonPaymentProvider()
        for payment in payments:
            order = await session.get(Order, payment.order_id)
            if order is None or order.status != OrderStatus.PENDING:
                continue
            try:
                confirmed = await provider.check_payment(order, payment)
            except Exception:
                continue
            if not confirmed:
                continue
            payment.status = PaymentStatus.CONFIRMED
            payment.confirmed_at = utcnow()
            order.status = OrderStatus.PAID
            await session.commit()
            await session.refresh(order, attribute_names=["user"])
            await notify.notify_order_event(order, "paid")
            await delivery_service.deliver_order(
                session, order, notifier=notify.notify_order_event
            )


async def _expire_orders() -> None:
    async with SessionLocal() as session:
        await orders_service.expire_stale_orders(session)


async def watcher_loop() -> None:
    while True:
        try:
            await _process_waiting_ton()
            await _expire_orders()
        except Exception:
            pass
        await asyncio.sleep(POLL_INTERVAL)
