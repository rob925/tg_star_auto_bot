"""Каталог товаров: пакеты звёзд и тарифы Premium.

`base_cost_usd` — ориентировочная цена закупки на Fragment (в USD), от которой
считается итоговая цена с наценкой. Реальная цена закупки фиксируется в момент
доставки через FragmentClient; здесь — оценка для витрины.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.db.models import ProductType


@dataclass(frozen=True)
class CatalogItem:
    product_type: ProductType
    quantity: int          # звёзды: кол-во; premium: месяцы
    base_cost_usd: float    # ориентир закупки на Fragment
    label: str
    badge: str | None = None  # маркетинговая метка ("ХИТ", "ВЫГОДНО")


# Пакеты звёзд. Цена закупки ~ $0.0145/звезда (ориентир Fragment, опт).
_STAR_UNIT_USD = 0.0145

STAR_PACKAGES: list[CatalogItem] = [
    CatalogItem(ProductType.STARS, 50, 50 * _STAR_UNIT_USD, "50 звёзд"),
    CatalogItem(ProductType.STARS, 75, 75 * _STAR_UNIT_USD, "75 звёзд"),
    CatalogItem(ProductType.STARS, 100, 100 * _STAR_UNIT_USD, "100 звёзд", "ХИТ"),
    CatalogItem(ProductType.STARS, 150, 150 * _STAR_UNIT_USD, "150 звёзд"),
    CatalogItem(ProductType.STARS, 250, 250 * _STAR_UNIT_USD, "250 звёзд", "ВЫГОДНО"),
    CatalogItem(ProductType.STARS, 350, 350 * _STAR_UNIT_USD, "350 звёзд"),
    CatalogItem(ProductType.STARS, 500, 500 * _STAR_UNIT_USD, "500 звёзд"),
    CatalogItem(ProductType.STARS, 1000, 1000 * _STAR_UNIT_USD, "1000 звёзд", "МАКС"),
]

PREMIUM_PLANS: list[CatalogItem] = [
    CatalogItem(ProductType.PREMIUM, 3, 11.99, "Premium 3 месяца"),
    CatalogItem(ProductType.PREMIUM, 6, 15.99, "Premium 6 месяцев", "ХИТ"),
    CatalogItem(ProductType.PREMIUM, 12, 26.99, "Premium 12 месяцев", "ВЫГОДНО"),
]


def all_items() -> list[CatalogItem]:
    return [*STAR_PACKAGES, *PREMIUM_PLANS]


def find_item(product_type: ProductType, quantity: int) -> CatalogItem | None:
    for item in all_items():
        if item.product_type == product_type and item.quantity == quantity:
            return item
    return None
