"""Команда /start, главное меню и информационные экраны."""
from __future__ import annotations

from html import escape
from pathlib import Path

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, FSInputFile, Message

from bot.api_client import get_catalog
from bot.config import ADMIN_IDS
from bot.keyboards.common import back_to_menu, help_menu, main_menu

router = Router()
COVER_IMAGE = Path(__file__).resolve().parents[1] / "assets" / "starshop_cover.png"

WELCOME = (
    "🌌 <b>StarShop</b>\n"
    "★ <b>Звёзды</b> для прокачки профиля, подарков друзьям и доступа к Telegram-контенту.\n"
    "◆ <b>Premium</b> для себя или в подарок по @username.\n\n"
    "💳 Оплата TON или картой. Доставка — быстро и аккуратно.\n"
    "Выбери категорию ниже или открой каталог."
)

HELP = (
    "💠 <b>Как это работает</b>\n\n"
    "01 · Открой каталог и выбери пакет\n"
    "02 · Укажи @username получателя\n"
    "03 · Оплати через TON или картой\n"
    "04 · Получи уведомление о доставке\n\n"
    "Если что-то пойдёт не так — напиши в поддержку."
)

SUPPORT_PROMPT = (
    "💬 <b>Поддержка</b>\n\n"
    "Напиши одним сообщением, что случилось. Я передам его администратору прямо сюда, в Telegram."
)


class Support(StatesGroup):
    waiting_for_message = State()


async def _send_welcome(message: Message) -> None:
    await message.answer_photo(
        FSInputFile(COVER_IMAGE),
        caption=WELCOME,
        reply_markup=main_menu(),
    )


async def _replace_with_welcome(call: CallbackQuery) -> None:
    try:
        await call.message.delete()
    except TelegramBadRequest:
        pass
    await _send_welcome(call.message)


async def _replace_with_text(call: CallbackQuery, text: str, reply_markup=None) -> None:
    try:
        await call.message.delete()
    except TelegramBadRequest:
        pass
    await call.message.answer(text, reply_markup=reply_markup or back_to_menu())


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await _send_welcome(message)


@router.callback_query(F.data == "menu")
async def cb_menu(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await _replace_with_welcome(call)
    await call.answer()


@router.callback_query(F.data == "help")
async def cb_help(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await _replace_with_text(call, HELP, reply_markup=help_menu())
    await call.answer()


@router.callback_query(F.data == "support")
async def cb_support(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Support.waiting_for_message)
    await _replace_with_text(call, SUPPORT_PROMPT)
    await call.answer()


@router.message(Support.waiting_for_message)
async def msg_support(message: Message, state: FSMContext) -> None:
    text = (message.text or message.caption or "").strip()
    if not text:
        await message.answer(
            "Пришли, пожалуйста, текстом: номер заказа, @username и что нужно проверить.",
            reply_markup=back_to_menu(),
        )
        return

    user = message.from_user
    username = f"@{user.username}" if user and user.username else "без username"
    full_name = escape(user.full_name) if user else "неизвестный пользователь"
    user_id = user.id if user else "unknown"
    safe_text = escape(text)

    admin_message = (
        "💬 <b>Новое сообщение в поддержку</b>\n\n"
        f"От: <b>{full_name}</b> ({username})\n"
        f"Telegram ID: <code>{user_id}</code>\n\n"
        f"{safe_text}"
    )

    delivered = 0
    for admin_id in ADMIN_IDS:
        try:
            await message.bot.send_message(admin_id, admin_message)
            delivered += 1
        except Exception:
            continue

    await state.clear()
    if delivered:
        await message.answer(
            "Спасибо, сообщение ушло в поддержку. Администратор увидит его в Telegram.",
            reply_markup=back_to_menu(),
        )
    else:
        await message.answer(
            "Не получилось отправить сообщение администратору. Попробуй чуть позже.",
            reply_markup=back_to_menu(),
        )


def _format_catalog(items: list[dict], title: str) -> str:
    lines = [f"{title}\n<code>выбор и оформление — в каталоге</code>\n"]
    for it in items:
        lines.append(
            f"• <b>{it['label']}</b>\n"
            f"  {it['price_display']:.0f} {it['display_currency']} · "
            f"~{it['price_ton']:.2f} TON"
        )
    lines.append("\n🌌 Продолжи через кнопку <b>Открыть каталог</b>.")
    return "\n".join(lines)


@router.callback_query(F.data.in_({"cat:stars", "cat:premium"}))
async def cb_catalog(call: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    try:
        catalog = await get_catalog()
    except Exception:
        await call.answer("Каталог временно недоступен", show_alert=True)
        return
    if call.data == "cat:stars":
        text = _format_catalog(catalog["stars"], "★ <b>Telegram Stars</b>")
    else:
        text = _format_catalog(catalog["premium"], "◆ <b>Telegram Premium</b>")
    await _replace_with_text(call, text)
    await call.answer()
