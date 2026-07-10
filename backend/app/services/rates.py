"""Курсы валют: TON↔USD и USD↔RUB с кэшированием.

Источники:
- TON/USD: tonapi.io (rates) или CoinGecko.
- USD/RUB: открытый источник курсов.
При недоступности используются безопасные фолбэк-значения, чтобы витрина
не падала; для боевого режима задайте свой источник/ключ.
"""
from __future__ import annotations

import time

import httpx

# Фолбэк-курсы (обновите при необходимости). Используются, только если сеть недоступна.
_FALLBACK_TON_USD = 3.0
_FALLBACK_USD_RUB = 90.0

_CACHE_TTL = 300  # сек
_cache: dict[str, tuple[float, float]] = {}  # key -> (value, expires_at)


def _cached(key: str) -> float | None:
    item = _cache.get(key)
    if item and item[1] > _monotonic():
        return item[0]
    return None


def _store(key: str, value: float) -> None:
    _cache[key] = (value, _monotonic() + _CACHE_TTL)


def _monotonic() -> float:
    return time.monotonic()


async def get_ton_usd() -> float:
    cached = _cached("ton_usd")
    if cached is not None:
        return cached
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                "https://tonapi.io/v2/rates",
                params={"tokens": "ton", "currencies": "usd"},
            )
            resp.raise_for_status()
            data = resp.json()
            value = float(data["rates"]["TON"]["prices"]["USD"])
    except Exception:
        value = _FALLBACK_TON_USD
    _store("ton_usd", value)
    return value


async def get_usd_rub() -> float:
    cached = _cached("usd_rub")
    if cached is not None:
        return cached
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(
                "https://api.exchangerate.host/latest",
                params={"base": "USD", "symbols": "RUB"},
            )
            resp.raise_for_status()
            value = float(resp.json()["rates"]["RUB"])
    except Exception:
        value = _FALLBACK_USD_RUB
    _store("usd_rub", value)
    return value


async def usd_to_ton(usd: float) -> float:
    ton_usd = await get_ton_usd()
    return usd / ton_usd if ton_usd else 0.0


async def usd_to_display(usd: float, currency: str) -> float:
    if currency.upper() == "USD":
        return usd
    if currency.upper() == "RUB":
        return usd * await get_usd_rub()
    return usd
