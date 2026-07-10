"""Просмотр заказов пользователя в боте."""
from __future__ import annotations

import httpx
from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

from bot.config import BACKEND_URL, INTERNAL_SECRET
from bot.keyboards.common import back_to_menu

router = Router()

_STATUS_RU = {
    "pending": "◷ ожидает оплаты",
    "paid": "◉ оплачен, в очереди",
    "delivering": "◇ доставляется",
    "delivered": "◆ доставлен",
    "failed": "△ ошибка доставки",
    "expired": "◌ просрочен",
    "refunded": "↶ возврат",
}

_PRODUCT_RU = {"stars": "★ звёзд", "premium": "◆ Premium мес."}


async def _replace_with_text(call: CallbackQuery, text: str) -> None:
    try:
        await call.message.delete()
    except TelegramBadRequest:
        pass
    await call.message.answer(text, reply_markup=back_to_menu())


@router.callback_query(F.data == "my_orders")
async def cb_my_orders(call: CallbackQuery) -> None:
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{BACKEND_URL}/api/orders/by-tg/{call.from_user.id}",
                headers={"X-Internal-Secret": INTERNAL_SECRET},
            )
            resp.raise_for_status()
            orders = resp.json()
    except Exception:
        await call.answer("Не удалось загрузить заказы", show_alert=True)
        return

    if not orders:
        await _replace_with_text(
            call,
            "🧾 <b>Заказов пока нет</b>\n"
            "<code>твоя история покупок появится здесь</code>\n\n"
            "Открой каталог и выбери первый пакет ★ или ◆.",
        )
        await call.answer()
        return

    lines = ["🧾 <b>Мои заказы</b>\n<code>последние операции</code>\n"]
    for o in orders[:15]:
        unit = _PRODUCT_RU.get(o["product_type"], o["product_type"])
        status = _STATUS_RU.get(o["status"], o["status"])
        lines.append(
            f"<code>#{o['id']}</code> · {o['quantity']} {unit}\n"
            f"@{o['recipient_username']} · "
            f"{o['price_display']:.0f} {o['display_currency']} · {status}"
        )
    await _replace_with_text(call, "\n".join(lines))
    await call.answer()
