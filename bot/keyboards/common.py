"""Клавиатуры бота."""
from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    WebAppInfo,
)

from bot.config import MINIAPP_URL

MINIAPP_BUILD_VERSION = "20260621-vercel-api-proxy"


def _miniapp_url() -> str:
    parts = urlsplit(MINIAPP_URL)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query["v"] = MINIAPP_BUILD_VERSION
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🌌 Открыть каталог",
                    web_app=WebAppInfo(url=_miniapp_url()),
                )
            ],
            [InlineKeyboardButton(text="★ Звёзды", callback_data="cat:stars")],
            [InlineKeyboardButton(text="◆ Premium", callback_data="cat:premium")],
            [InlineKeyboardButton(text="🧾 Мои заказы", callback_data="my_orders")],
            [InlineKeyboardButton(text="💠 Помощь", callback_data="help")],
        ]
    )


def back_to_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="‹ Назад в меню", callback_data="menu")]
        ]
    )


def help_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💬 Поддержка", callback_data="support")],
            [InlineKeyboardButton(text="‹ Назад в меню", callback_data="menu")],
        ]
    )
