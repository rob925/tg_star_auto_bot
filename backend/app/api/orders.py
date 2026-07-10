"""Создание заказов и список заказов пользователя."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import authenticate, get_db
from app.config import get_settings
from app.db.models import User
from app.schemas import CreateOrderIn, MyOrdersIn, OrderOut
from app.services import orders as orders_service
from app.services.orders import OrderError

router = APIRouter(prefix="/api/orders", tags=["orders"])


def _to_out(order) -> OrderOut:
    return OrderOut(
        id=order.id,
        product_type=order.product_type,
        quantity=order.quantity,
        recipient_username=order.recipient_username,
        price_ton=order.price_ton,
        price_display=order.price_display,
        display_currency=order.display_currency,
        status=order.status.value,
    )


@router.post("", response_model=OrderOut)
async def create_order(
    body: CreateOrderIn, session: AsyncSession = Depends(get_db)
) -> OrderOut:
    user = await authenticate(body.init_data, session)
    try:
        order = await orders_service.create_order(
            session,
            user=user,
            product_type=body.product_type,
            quantity=body.quantity,
            recipient_username=body.recipient_username,
        )
    except OrderError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return _to_out(order)


@router.post("/my", response_model=list[OrderOut])
async def my_orders(
    body: MyOrdersIn, session: AsyncSession = Depends(get_db)
) -> list[OrderOut]:
    user = await authenticate(body.init_data, session)
    orders = await orders_service.list_user_orders(session, user.id)
    return [_to_out(o) for o in orders]


@router.get("/by-tg/{tg_id}", response_model=list[OrderOut])
async def orders_by_tg(
    tg_id: int,
    x_internal_secret: str | None = Header(default=None),
    session: AsyncSession = Depends(get_db),
) -> list[OrderOut]:
    """Заказы пользователя по Telegram ID. Для бота (внутренний секрет)."""
    if x_internal_secret != get_settings().internal_secret:
        raise HTTPException(status_code=403, detail="forbidden")
    result = await session.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if user is None:
        return []
    orders = await orders_service.list_user_orders(session, user.id)
    return [_to_out(o) for o in orders]
