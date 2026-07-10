"""Pydantic-схемы запросов/ответов API."""
from __future__ import annotations

from pydantic import BaseModel, Field

from app.db.models import ProductType


class CatalogItemOut(BaseModel):
    product_type: ProductType
    quantity: int
    label: str
    badge: str | None = None
    price_display: float
    price_ton: float
    display_currency: str


class CatalogOut(BaseModel):
    stars: list[CatalogItemOut]
    premium: list[CatalogItemOut]
    display_currency: str


class CreateOrderIn(BaseModel):
    init_data: str = Field(..., description="Telegram WebApp initData")
    product_type: ProductType
    quantity: int
    recipient_username: str


class OrderOut(BaseModel):
    id: int
    product_type: ProductType
    quantity: int
    recipient_username: str
    price_ton: float
    price_display: float
    display_currency: str
    status: str


class CreatePaymentIn(BaseModel):
    init_data: str
    order_id: int
    method: str  # "ton" | "card"


class InvoiceOut(BaseModel):
    method: str
    order_id: int
    status: str
    pay_to: str | None = None
    amount_ton: float | None = None
    comment: str | None = None
    ton_deeplink: str | None = None
    payment_url: str | None = None
    expires_in_minutes: int


class PaymentStatusOut(BaseModel):
    order_id: int
    payment_status: str
    order_status: str


class CheckPaymentIn(BaseModel):
    init_data: str
    order_id: int


class MyOrdersIn(BaseModel):
    init_data: str
