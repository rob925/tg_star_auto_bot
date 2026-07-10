"""Админ-команды бота: статистика, наценка, повтор доставки, возврат."""
from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot import api_client
from bot.config import is_admin

router = Router()


def _deny(message: Message) -> bool:
    return not is_admin(message.from_user.id)


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if _deny(message):
        return
    await message.answer(
        "💠 <b>Админ-панель</b>\n"
        "<code>операционный центр StarShop</code>\n\n"
        "/stats — статистика\n"
        "/markup <code>N</code> — установить наценку, %\n"
        "/retry <code>ID</code> — повторить доставку\n"
        "/refund <code>ID</code> — пометить возврат"
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message) -> None:
    if _deny(message):
        return
    try:
        s = await api_client.admin_stats()
    except Exception as exc:
        await message.answer(f"△ Ошибка: {exc}")
        return
    await message.answer(
        "🌌 <b>Статистика</b>\n"
        "<code>каталог и доставки</code>\n\n"
        f"Всего заказов: {s['orders_total']}\n"
        f"Оплачено / в очереди: {s['orders_paid']}\n"
        f"Доставлено: {s['orders_delivered']}\n"
        f"Ошибки: {s['orders_failed']}\n"
        f"Выручка: {s['revenue_ton']:.2f} TON\n"
        f"Наценка: {s['markup_pct']:.1f}%"
    )


@router.message(Command("markup"))
async def cmd_markup(message: Message) -> None:
    if _deny(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2:
        await message.answer("Использование: /markup 15")
        return
    try:
        value = float(parts[1])
        res = await api_client.admin_set_markup(value)
    except Exception as exc:
        await message.answer(f"△ Ошибка: {exc}")
        return
    await message.answer(f"◆ Наценка установлена: {res['markup_pct']}%")


@router.message(Command("retry"))
async def cmd_retry(message: Message) -> None:
    if _deny(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Использование: /retry 123")
        return
    try:
        res = await api_client.admin_retry(int(parts[1]))
    except Exception as exc:
        await message.answer(f"△ Ошибка: {exc}")
        return
    ok = "◆ успешно" if res.get("ok") else "△ не удалось"
    await message.answer(f"Повтор доставки #{parts[1]}: {ok} (статус: {res.get('status')})")


@router.message(Command("refund"))
async def cmd_refund(message: Message) -> None:
    if _deny(message):
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Использование: /refund 123")
        return
    try:
        res = await api_client.admin_refund(int(parts[1]))
    except Exception as exc:
        await message.answer(f"△ Ошибка: {exc}")
        return
    await message.answer(f"↶ Заказ #{parts[1]} помечен возвратом (статус: {res.get('status')})")
