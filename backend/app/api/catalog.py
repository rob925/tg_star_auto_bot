"""Каталог товаров с актуальными ценами."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.config import get_settings
from app.schemas import CatalogItemOut, CatalogOut
from app.services import pricing, settings_store
from app.services.catalog import PREMIUM_PLANS, STAR_PACKAGES

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


@router.get("", response_model=CatalogOut)
async def get_catalog(session: AsyncSession = Depends(get_db)) -> CatalogOut:
    settings = get_settings()
    markup = await settings_store.get_markup_pct(session)
    currency = settings.display_currency

    async def to_out(items) -> list[CatalogItemOut]:
        out = []
        for item in items:
            price = await pricing.calculate(item, markup, currency)
            out.append(
                CatalogItemOut(
                    product_type=item.product_type,
                    quantity=item.quantity,
                    label=item.label,
                    badge=item.badge,
                    price_display=price.price_display,
                    price_ton=price.price_ton,
                    display_currency=price.display_currency,
                )
            )
        return out

    return CatalogOut(
        stars=await to_out(STAR_PACKAGES),
        premium=await to_out(PREMIUM_PLANS),
        display_currency=currency,
    )
