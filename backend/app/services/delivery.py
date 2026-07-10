"""Доставка заказа: закупка на Fragment после подтверждения оплаты.

Вызывается после перевода заказа в статус PAID. Делает попытки покупки через
FragmentClient; при успехе помечает заказ DELIVERED, при неудаче — FAILED и
уведомляет владельца. Уведомления клиенту/владельцу отправляются через колбэк
notifier, чтобы сервис не зависел напрямую от бота.
"""
from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import DeliveryLog, Order, OrderStatus
from app.fragment.client import FragmentClient, FragmentNotConfigured

# notifier(order, event) — event: "delivered" | "failed" | "needs_manual"
Notifier = Callable[[Order, str], Awaitable[None]]

MAX_ATTEMPTS = 3
RETRY_BASE_DELAY = 3  # сек, экспоненциально


async def deliver_order(
    session: AsyncSession,
    order: Order,
    *,
    client: FragmentClient | None = None,
    notifier: Notifier | None = None,
) -> bool:
    """Выполнить доставку заказа. Возвращает True при успехе."""
    if order.status not in (OrderStatus.PAID, OrderStatus.FAILED):
        return False

    client = client or FragmentClient()
    order.status = OrderStatus.DELIVERING
    await session.commit()

    last_error = ""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            tx_hash = await client.dispatch(
                order.product_type, order.recipient_username, order.quantity
            )
        except FragmentNotConfigured as exc:
            # Доставка не настроена — оставляем в очереди (PAID), зовём владельца.
            order.status = OrderStatus.PAID
            session.add(
                DeliveryLog(order_id=order.id, success=False, message=str(exc))
            )
            await session.commit()
            if notifier:
                await notifier(order, "needs_manual")
            return False
        except Exception as exc:  # noqa: BLE001 - логируем любую ошибку доставки
            last_error = str(exc)
            session.add(
                DeliveryLog(
                    order_id=order.id,
                    success=False,
                    message=f"Попытка {attempt}: {last_error}",
                )
            )
            await session.commit()
            if attempt < MAX_ATTEMPTS:
                await asyncio.sleep(RETRY_BASE_DELAY * 2 ** (attempt - 1))
            continue
        else:
            order.status = OrderStatus.DELIVERED
            session.add(
                DeliveryLog(
                    order_id=order.id,
                    success=True,
                    message="Доставлено",
                    tx_hash=tx_hash,
                )
            )
            await session.commit()
            if notifier:
                await notifier(order, "delivered")
            return True

    # Все попытки исчерпаны.
    order.status = OrderStatus.FAILED
    await session.commit()
    if notifier:
        await notifier(order, "failed")
    return False
