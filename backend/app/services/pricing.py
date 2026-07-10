"""Расчёт цены заказа: база закупки + наценка → TON и валюта отображения."""
from __future__ import annotations

from dataclasses import dataclass

from app.services import rates
from app.services.catalog import CatalogItem


@dataclass(frozen=True)
class Price:
    base_cost_usd: float   # ориентир закупки на Fragment
    base_cost_ton: float   # то же в TON
    markup_pct: float
    price_usd: float       # к оплате клиентом, USD
    price_ton: float       # к оплате клиентом, TON (крипто-оплата)
    price_display: float   # к оплате в валюте отображения (округлённо)
    display_currency: str


def _round_display(value: float, currency: str) -> float:
    """Округление под валюту: рубли — до целых, USD — до сотых."""
    if currency.upper() == "RUB":
        return float(round(value))
    return round(value, 2)


async def calculate(item: CatalogItem, markup_pct: float, display_currency: str) -> Price:
    base_usd = item.base_cost_usd
    price_usd = base_usd * (1 + markup_pct / 100)

    base_ton = await rates.usd_to_ton(base_usd)
    price_ton = await rates.usd_to_ton(price_usd)
    display_raw = await rates.usd_to_display(price_usd, display_currency)

    return Price(
        base_cost_usd=round(base_usd, 4),
        base_cost_ton=round(base_ton, 4),
        markup_pct=markup_pct,
        price_usd=round(price_usd, 2),
        price_ton=round(price_ton, 4),
        price_display=_round_display(display_raw, display_currency),
        display_currency=display_currency.upper(),
    )
