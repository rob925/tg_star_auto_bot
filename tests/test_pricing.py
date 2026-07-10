"""Тесты расчёта цены (с подменой курсов)."""
from __future__ import annotations

import pytest

from app.db.models import ProductType
from app.services import pricing, rates
from app.services.catalog import CatalogItem


@pytest.fixture(autouse=True)
def _fixed_rates(monkeypatch):
    async def fake_ton_usd():
        return 3.0  # 1 TON = $3

    async def fake_usd_rub():
        return 90.0  # $1 = 90 ₽

    monkeypatch.setattr(rates, "get_ton_usd", fake_ton_usd)
    monkeypatch.setattr(rates, "get_usd_rub", fake_usd_rub)


@pytest.mark.asyncio
async def test_markup_applied():
    item = CatalogItem(ProductType.STARS, 100, 1.45, "100 звёзд")
    price = await pricing.calculate(item, markup_pct=20, display_currency="USD")
    # 1.45 * 1.2 = 1.74 USD
    assert price.price_usd == pytest.approx(1.74, abs=0.001)
    # в TON: 1.74 / 3 = 0.58
    assert price.price_ton == pytest.approx(0.58, abs=0.001)


@pytest.mark.asyncio
async def test_rub_rounded_to_integer():
    item = CatalogItem(ProductType.PREMIUM, 6, 15.99, "Premium 6")
    price = await pricing.calculate(item, markup_pct=10, display_currency="RUB")
    # 15.99 * 1.1 = 17.589 USD -> 17.589 * 90 = 1583.01 ₽ -> округление до целого
    assert price.display_currency == "RUB"
    assert price.price_display == float(round(17.589 * 90))


@pytest.mark.asyncio
async def test_zero_markup():
    item = CatalogItem(ProductType.STARS, 50, 0.73, "50 звёзд")
    price = await pricing.calculate(item, markup_pct=0, display_currency="USD")
    # без наценки цена равна базовой (с округлением до сотых)
    assert price.price_usd == pytest.approx(0.73, abs=0.001)
    assert price.markup_pct == 0
