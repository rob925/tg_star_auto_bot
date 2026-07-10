"""Конфигурация приложения из переменных окружения."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_settings.sources.types import NoDecode
from typing import Annotated

# Загружаем .env вручную и удаляем пустые значения для list-полей:
# pydantic_settings пытается json.loads("") и падает, даже если поле не задано
ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ROOT_ENV if ROOT_ENV.exists() else None)
for _k in ("CORS_ORIGINS", "ADMIN_IDS"):
    if _k in os.environ and not os.environ[_k].strip():
        del os.environ[_k]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        extra="ignore",
        env_ignore_empty=True,
    )

    # Telegram
    bot_token: str = ""
    admin_ids: Annotated[list[int], NoDecode] = []
    miniapp_url: str = "https://example.com"

    # Backend
    backend_url: str = "http://localhost:8000"
    internal_secret: str = "change-me-please"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]

    # DB
    database_url: str = "sqlite+aiosqlite:///./shop.db"

    # TON
    ton_wallet_mnemonic: str = ""
    ton_wallet_address: str = ""
    ton_api_provider: str = "tonapi"
    ton_api_key: str = ""

    # Fragment
    fragment_cookie: str = ""
    fragment_hash: str = ""

    # ЮKassa
    yookassa_shop_id: str = ""
    yookassa_secret_key: str = ""
    yookassa_enabled: bool = False

    # Ценообразование
    markup_pct: float = 15.0
    display_currency: str = "RUB"
    order_ttl_minutes: int = 30

    @field_validator("admin_ids", mode="before")
    @classmethod
    def _parse_admin_ids(cls, v: object) -> object:
        if isinstance(v, str):
            return [int(x) for x in v.split(",") if x.strip()]
        return v

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors(cls, v: object) -> object:
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return v

    @property
    def ton_mnemonic_words(self) -> list[str]:
        return self.ton_wallet_mnemonic.split()

    def is_admin(self, user_id: int) -> bool:
        return user_id in self.admin_ids


@lru_cache
def get_settings() -> Settings:
    return Settings()
