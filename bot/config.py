"""Конфигурация бота (читает тот же .env, что и backend)."""
from __future__ import annotations

import os

from dotenv import load_dotenv

load_dotenv()


def _admin_ids() -> list[int]:
    raw = os.getenv("ADMIN_IDS", "")
    return [int(x) for x in raw.split(",") if x.strip()]


BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = _admin_ids()
MINIAPP_URL = os.getenv("MINIAPP_URL", "https://example.com")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")
INTERNAL_SECRET = os.getenv("INTERNAL_SECRET", "change-me-please")


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS
