"""Модели базы данных."""
from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import (
    BigInteger,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class ProductType(str, enum.Enum):
    STARS = "stars"
    PREMIUM = "premium"


class OrderStatus(str, enum.Enum):
    PENDING = "pending"        # создан, ждёт оплаты
    PAID = "paid"              # оплачен, в очереди на доставку
    DELIVERING = "delivering"  # идёт закупка/доставка на Fragment
    DELIVERED = "delivered"    # успешно доставлен
    FAILED = "failed"          # доставка не удалась
    EXPIRED = "expired"        # не оплачен в срок
    REFUNDED = "refunded"      # возвращён


class PaymentMethod(str, enum.Enum):
    TON = "ton"
    CARD = "card"  # ЮKassa (карты РФ / СБП)


class PaymentStatus(str, enum.Enum):
    WAITING = "waiting"
    CONFIRMED = "confirmed"
    EXPIRED = "expired"
    FAILED = "failed"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    orders: Mapped[list["Order"]] = relationship(back_populates="user")


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    product_type: Mapped[ProductType] = mapped_column(Enum(ProductType))
    # для STARS — количество звёзд; для PREMIUM — срок в месяцах (3/6/12)
    quantity: Mapped[int] = mapped_column(Integer)
    recipient_username: Mapped[str] = mapped_column(String(64))

    # цены
    base_cost_ton: Mapped[float] = mapped_column(Float, default=0.0)   # закупка на Fragment
    price_ton: Mapped[float] = mapped_column(Float, default=0.0)        # к оплате клиентом в TON
    price_display: Mapped[float] = mapped_column(Float, default=0.0)    # к оплате в валюте отображения
    display_currency: Mapped[str] = mapped_column(String(8), default="RUB")

    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus), default=OrderStatus.PENDING, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    user: Mapped["User"] = relationship(back_populates="orders")
    payment: Mapped["Payment | None"] = relationship(
        back_populates="order", uselist=False
    )
    delivery_logs: Mapped[list["DeliveryLog"]] = relationship(back_populates="order")


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), unique=True, index=True)

    method: Mapped[PaymentMethod] = mapped_column(Enum(PaymentMethod))
    status: Mapped[PaymentStatus] = mapped_column(
        Enum(PaymentStatus), default=PaymentStatus.WAITING, index=True
    )

    amount_ton: Mapped[float] = mapped_column(Float, default=0.0)
    # уникальный комментарий/назначение платежа для сопоставления (обычно = order_id-nonce)
    comment: Mapped[str] = mapped_column(String(128), default="")
    # для карт — id платежа во внешней системе
    external_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # хэш TON-транзакции после подтверждения
    tx_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    order: Mapped["Order"] = relationship(back_populates="payment")


class DeliveryLog(Base):
    __tablename__ = "delivery_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    success: Mapped[bool] = mapped_column(default=False)
    message: Mapped[str] = mapped_column(Text, default="")
    tx_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    order: Mapped["Order"] = relationship(back_populates="delivery_logs")


class Setting(Base):
    """Ключ-значение для настроек, правимых из админки (наценка и т.п.)."""

    __tablename__ = "settings"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    value: Mapped[str] = mapped_column(String(256))
