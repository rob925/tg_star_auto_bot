"""Админ-API. Защищён внутренним секретом (вызывается ботом, который сам
проверяет, что пользователь — администратор)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.config import get_settings
from app.db.models import Order, OrderStatus, Payment, PaymentStatus
from app.services import delivery as delivery_service
from app.services import notify, settings_store

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _check_secret(x_internal_secret: str | None) -> None:
    settings = get_settings()
    if not x_internal_secret or x_internal_secret != settings.internal_secret:
        raise HTTPException(status_code=403, detail="forbidden")


class StatsOut(BaseModel):
    orders_total: int
    orders_paid: int
    orders_delivered: int
    orders_failed: int
    revenue_ton: float
    markup_pct: float


class MarkupIn(BaseModel):
    markup_pct: float


@router.get("/stats", response_model=StatsOut)
async def stats(
    x_internal_secret: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> StatsOut:
    _check_secret(x_internal_secret)

    async def count(*conds) -> int:
        q = select(func.count()).select_from(Order)
        for c in conds:
            q = q.where(c)
        return int((await session.execute(q)).scalar() or 0)

    revenue = (
        await session.execute(
            select(func.coalesce(func.sum(Payment.amount_ton), 0.0)).where(
                Payment.status == PaymentStatus.CONFIRMED
            )
        )
    ).scalar() or 0.0

    return StatsOut(
        orders_total=await count(),
        orders_paid=await count(Order.status == OrderStatus.PAID),
        orders_delivered=await count(Order.status == OrderStatus.DELIVERED),
        orders_failed=await count(Order.status == OrderStatus.FAILED),
        revenue_ton=round(float(revenue), 4),
        markup_pct=await settings_store.get_markup_pct(session),
    )


@router.post("/markup")
async def set_markup(
    body: MarkupIn,
    x_internal_secret: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    _check_secret(x_internal_secret)
    if body.markup_pct < 0 or body.markup_pct > 1000:
        raise HTTPException(status_code=400, detail="Наценка вне диапазона 0..1000")
    await settings_store.set_markup_pct(session, body.markup_pct)
    return {"ok": True, "markup_pct": body.markup_pct}


@router.post("/orders/{order_id}/retry")
async def retry_delivery(
    order_id: int,
    x_internal_secret: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Повторить доставку оплаченного/проваленного заказа вручную."""
    _check_secret(x_internal_secret)
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    await session.refresh(order, attribute_names=["user"])
    ok = await delivery_service.deliver_order(
        session, order, notifier=notify.notify_order_event
    )
    return {"ok": ok, "status": order.status.value}


@router.post("/orders/{order_id}/refund")
async def mark_refunded(
    order_id: int,
    x_internal_secret: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> dict:
    """Пометить заказ возвращённым (сам возврат средств выполняется владельцем вручную)."""
    _check_secret(x_internal_secret)
    order = await session.get(Order, order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="Заказ не найден")
    order.status = OrderStatus.REFUNDED
    await session.commit()
    return {"ok": True, "status": order.status.value}
