"""Тесты валидации Telegram initData."""
from __future__ import annotations

import hashlib
import hmac
import time
from urllib.parse import urlencode

import pytest

from app.config import get_settings
from app.security import InitDataError, validate_init_data

BOT_TOKEN = "test:token-123"


def _make_init_data(token: str, *, auth_date: int | None = None) -> str:
    if auth_date is None:
        auth_date = int(time.time())
    fields = {
        "auth_date": str(auth_date),
        "query_id": "AAA",
        "user": '{"id":42,"first_name":"Ivan","username":"ivan"}',
    }
    data_check_string = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    h = hmac.new(secret, data_check_string.encode(), hashlib.sha256).hexdigest()
    fields["hash"] = h
    return urlencode(fields)


@pytest.fixture(autouse=True)
def _set_token(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("BOT_TOKEN", BOT_TOKEN)
    yield
    get_settings.cache_clear()


def test_valid_init_data():
    init_data = _make_init_data(BOT_TOKEN)
    parsed = validate_init_data(init_data)
    assert parsed["user"]["id"] == 42
    assert parsed["user"]["username"] == "ivan"


def test_invalid_signature():
    init_data = _make_init_data("wrong:token")
    with pytest.raises(InitDataError):
        validate_init_data(init_data)


def test_expired():
    old = int(time.time()) - 100000
    init_data = _make_init_data(BOT_TOKEN, auth_date=old)
    with pytest.raises(InitDataError):
        validate_init_data(init_data, max_age_seconds=3600)


def test_missing_hash():
    with pytest.raises(InitDataError):
        validate_init_data("auth_date=123&user=%7B%7D")
