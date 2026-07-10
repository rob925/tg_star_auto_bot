"""Настройки, правимые в рантайме (наценка), хранятся в таблице settings.

Фолбэк — значение из .env, если ключ ещё не задан в БД.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db.models import Setting

KEY_MARKUP = "markup_pct"


async def get_markup_pct(session: AsyncSession) -> float:
    row = await session.get(Setting, KEY_MARKUP)
    if row is not None:
        try:
            return float(row.value)
        except ValueError:
            pass
    return get_settings().markup_pct


async def set_markup_pct(session: AsyncSession, value: float) -> None:
    row = await session.get(Setting, KEY_MARKUP)
    if row is None:
        row = Setting(key=KEY_MARKUP, value=str(value))
        session.add(row)
    else:
        row.value = str(value)
    await session.commit()


async def all_settings(session: AsyncSession) -> dict[str, str]:
    result = await session.execute(select(Setting))
    return {row.key: row.value for row in result.scalars()}
