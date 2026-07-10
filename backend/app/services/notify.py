"""Отправка уведомлений в Telegram через Bot API (без зависимости от процесса бота)."""
from __future__ import annotations

import httpx

from app.config import get_settings
from app.db.models import Order, OrderStatus


def _product_label(order: Order) -> str:
    if order.product_type.value == "stars":
        return f"⭐ {order.quantity} звёзд"
    return f"💎 Premium {order.quantity} мес."


async def send_message(chat_id: int, text: str) -> None:
    settings = get_settings()
    if not settings.bot_token:
        return
    url = f"https://api.telegram.org/bot{settings.bot_token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            await client.post(
                url,
                json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            )
    except Exception:
        pass  # уведомление не критично для бизнес-логики


async def notify_order_event(order: Order, event: str) -> None:
    """Уведомить клиента и/или владельца о событии заказа."""
    settings = get_settings()
    label = _product_label(order)
    client_chat = order.user.tg_id if order.user else None

    if event == "delivered" and client_chat:
        await send_message(
            client_chat,
            f"✅ Заказ #{order.id} доставлен!\n{label} → @{order.recipient_username}",
        )
    elif event == "failed" and client_chat:
        await send_message(
            client_chat,
            f"⚠️ Заказ #{order.id} не удалось доставить. "
            f"Мы свяжемся с вами по возврату.\n{label}",
        )

    if event in ("failed", "needs_manual"):
        for admin_id in settings.admin_ids:
            await send_message(
                admin_id,
                f"🔔 Заказ #{order.id} требует внимания ({event}).\n"
                f"{label} → @{order.recipient_username}\n"
                f"Статус: {order.status.value}",
            )

    if event == "paid" and settings.admin_ids:
        for admin_id in settings.admin_ids:
            await send_message(
                admin_id,
                f"💰 Оплачен заказ #{order.id}: {label} → @{order.recipient_username}",
            )
