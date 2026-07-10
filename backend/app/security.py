"""Проверка Telegram WebApp initData и доступа администратора.

Алгоритм проверки initData описан в документации Telegram:
https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app
"""
from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl

from app.config import get_settings


class InitDataError(Exception):
    """initData невалиден или просрочен."""


def _secret_key(bot_token: str) -> bytes:
    return hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()


def validate_init_data(init_data: str, *, max_age_seconds: int = 86400) -> dict:
    """Проверить подпись initData и вернуть распарсенные поля.

    Бросает InitDataError при невалидной подписи или просрочке.
    Возвращает dict с полями initData, включая распарсенный `user`.
    """
    settings = get_settings()
    if not settings.bot_token:
        raise InitDataError("BOT_TOKEN не задан на сервере")

    pairs = dict(parse_qsl(init_data, keep_blank_values=True))
    received_hash = pairs.pop("hash", None)
    if not received_hash:
        raise InitDataError("Отсутствует hash")

    data_check_string = "\n".join(
        f"{k}={pairs[k]}" for k in sorted(pairs.keys())
    )
    secret = _secret_key(settings.bot_token)
    calculated = hmac.new(
        secret, data_check_string.encode(), hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(calculated, received_hash):
        raise InitDataError("Неверная подпись initData")

    auth_date = int(pairs.get("auth_date", "0"))
    if max_age_seconds and time.time() - auth_date > max_age_seconds:
        raise InitDataError("initData просрочен")

    if "user" in pairs:
        try:
            pairs["user"] = json.loads(pairs["user"])
        except json.JSONDecodeError as exc:  # pragma: no cover - защита
            raise InitDataError("Не удалось разобрать поле user") from exc

    return pairs
