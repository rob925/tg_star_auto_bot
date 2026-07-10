"""Общие зависимости API: проверка initData и получение пользователя."""
from __future__ import annotations

from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import User
from app.db.session import get_session
from app.security import InitDataError, validate_init_data
from app.services import orders as orders_service


async def authenticate(init_data: str, session: AsyncSession) -> User:
    """Проверить initData и вернуть/создать пользователя."""
    try:
        parsed = validate_init_data(init_data)
    except InitDataError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    tg_user = parsed.get("user")
    if not tg_user or "id" not in tg_user:
        raise HTTPException(status_code=401, detail="initData без пользователя")

    return await orders_service.get_or_create_user(
        session,
        tg_id=int(tg_user["id"]),
        username=tg_user.get("username"),
        first_name=tg_user.get("first_name"),
    )


async def get_db() -> AsyncSession:  # noqa: D401 - реэкспорт зависимости
    async for s in get_session():
        yield s
