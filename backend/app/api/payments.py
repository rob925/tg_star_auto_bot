"""Создание счетов на оплату и проверка статуса."""
from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import authenticate, get_db
from app.config import get_settings
from app.db.models import (
    Order,
    OrderStatus,
    Payment,
    PaymentMethod,
    PaymentStatus,
)
from app.db.session import SessionLocal
from app.payments.base import PaymentProvider
from app.payments.ton import TonPaymentProvider
from app.payments.yookassa import YookassaNotConfigured, YookassaPaymentProvider
from app.schemas import CheckPaymentIn, CreatePaymentIn, InvoiceOut, PaymentStatusOut
from app.services import delivery as delivery_service
from app.services import notify
from app.services.orders import mark_paid

router = APIRouter(prefix="/api/payments", tags=["payments"])


def _provider(method: str) -> PaymentProvider:
    if method == "ton":
        return TonPaymentProvider()
    if method == "card":
        return YookassaPaymentProvider()
    raise HTTPException(status_code=400, detail="Неизвестный способ оплаты")


async def _load_order(session: AsyncSession, order_id: int, user_id: int) -> Order:
    order = await session.get(Order, order_id)
    if order is None or order.user_id != user_id:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    return order


@router.post("", response_model=InvoiceOut)
async def create_payment(
    body: CreatePaymentIn, session: AsyncSession = Depends(get_db)
) -> InvoiceOut:
    user = await authenticate(body.init_data, session)
    order = await _load_order(session, body.order_id, user.id)

    if order.status != OrderStatus.PENDING:
        raise HTTPException(status_code=400, detail="Заказ уже обрабатывается")

    provider = _provider(body.method)

    # один платёж на заказ — переиспользуем существующий
    payment = order.payment
    if payment is None:
        comment = f"order-{order.id}"
        payment = Payment(
            order_id=order.id,
            method=PaymentMethod(body.method),
            status=PaymentStatus.WAITING,
            amount_ton=order.price_ton,
            comment=comment,
        )
        session.add(payment)
        await session.commit()
        await session.refresh(payment)

    try:
        invoice = await provider.create_invoice(order, payment)
    except YookassaNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if invoice.external_id:
        payment.external_id = invoice.external_id
        await session.commit()

    settings = get_settings()
    return InvoiceOut(
        method=invoice.method,
        order_id=order.id,
        status=payment.status.value,
        pay_to=invoice.pay_to,
        amount_ton=invoice.amount_ton,
        comment=invoice.comment,
        ton_deeplink=invoice.ton_deeplink,
        payment_url=invoice.payment_url,
        expires_in_minutes=settings.order_ttl_minutes,
    )


@router.post("/check", response_model=PaymentStatusOut)
async def check_payment(
    body: CheckPaymentIn, session: AsyncSession = Depends(get_db)
) -> PaymentStatusOut:
    """Проверить оплату по запросу из Mini App. При подтверждении — запустить доставку."""
    user = await authenticate(body.init_data, session)
    order = await _load_order(session, body.order_id, user.id)
    payment = order.payment
    if payment is None:
        raise HTTPException(status_code=400, detail="Счёт не создан")

    if payment.status == PaymentStatus.WAITING:
        provider = _provider(payment.method.value)
        confirmed = await provider.check_payment(order, payment)
        if confirmed:
            await _confirm_and_deliver(session, order, payment)

    return PaymentStatusOut(
        order_id=order.id,
        payment_status=payment.status.value,
        order_status=order.status.value,
    )


async def _confirm_and_deliver(
    session: AsyncSession, order: Order, payment: Payment
) -> None:
    from app.db.models import utcnow

    payment.status = PaymentStatus.CONFIRMED
    payment.confirmed_at = utcnow()
    await mark_paid(session, order)
    await session.commit()

    # уведомить владельца об оплате и запустить доставку в фоне
    await session.refresh(order, attribute_names=["user"])
    await notify.notify_order_event(order, "paid")
    asyncio.create_task(_deliver_in_background(order.id))


async def _deliver_in_background(order_id: int) -> None:
    """Доставка в отдельной сессии, чтобы не держать запрос клиента."""
    async with SessionLocal() as session:
        order = await session.get(Order, order_id)
        if order is None:
            return
        await session.refresh(order, attribute_names=["user"])
        await delivery_service.deliver_order(
            session, order, notifier=notify.notify_order_event
        )
