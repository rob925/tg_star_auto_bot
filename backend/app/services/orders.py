"""Жизненный цикл заказа: создание, оплата, доставка, истечение."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import (
    Order,
    OrderStatus,
    ProductType,
    User,
    utcnow,
)
from app.services import pricing, settings_store
from app.services.catalog import find_item


class OrderError(Exception):
    """Ошибка создания/обработки заказа."""


async def get_or_create_user(
    session: AsyncSession, tg_id: int, username: str | None, first_name: str | None
) -> User:
    result = await session.execute(select(User).where(User.tg_id == tg_id))
    user = result.scalar_one_or_none()
    if user is None:
        user = User(tg_id=tg_id, username=username, first_name=first_name)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    else:
        # обновляем профиль на случай смены username
        if user.username != username or user.first_name != first_name:
            user.username = username
            user.first_name = first_name
            await session.commit()
    return user


def _normalize_username(raw: str) -> str:
    name = raw.strip().lstrip("@")
    if not name:
        raise OrderError("Не указан получатель")
    if not all(c.isalnum() or c == "_" for c in name):
        raise OrderError("Некорректный username получателя")
    return name


async def create_order(
    session: AsyncSession,
    *,
    user: User,
    product_type: ProductType,
    quantity: int,
    recipient_username: str,
) -> Order:
    item = find_item(product_type, quantity)
    if item is None:
        raise OrderError("Товар не найден в каталоге")

    recipient = _normalize_username(recipient_username)
    settings = get_settings()
    markup = await settings_store.get_markup_pct(session)
    price = await pricing.calculate(item, markup, settings.display_currency)

    order = Order(
        user_id=user.id,
        product_type=product_type,
        quantity=quantity,
        recipient_username=recipient,
        base_cost_ton=price.base_cost_ton,
        price_ton=price.price_ton,
        price_display=price.price_display,
        display_currency=price.display_currency,
        status=OrderStatus.PENDING,
    )
    session.add(order)
    await session.commit()
    await session.refresh(order)
    return order


async def list_user_orders(session: AsyncSession, user_id: int, limit: int = 20) -> list[Order]:
    result = await session.execute(
        select(Order)
        .where(Order.user_id == user_id)
        .order_by(Order.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars())


async def mark_paid(session: AsyncSession, order: Order) -> None:
    order.status = OrderStatus.PAID
    await session.commit()


async def expire_stale_orders(session: AsyncSession) -> int:
    """Перевести просроченные неоплаченные заказы в EXPIRED. Возвращает кол-во."""
    ttl = get_settings().order_ttl_minutes
    threshold = utcnow() - timedelta(minutes=ttl)
    result = await session.execute(
        select(Order).where(
            Order.status == OrderStatus.PENDING, Order.created_at < threshold
        )
    )
    stale = list(result.scalars())
    for order in stale:
        order.status = OrderStatus.EXPIRED
    if stale:
        await session.commit()
    return len(stale)
