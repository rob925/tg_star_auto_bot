"""Интеграционный тест жизненного цикла заказа на in-memory SQLite."""
from __future__ import annotations

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.models import Base, OrderStatus, ProductType
from app.services import delivery as delivery_service
from app.services import orders as orders_service
from app.services import rates


@pytest_asyncio.fixture
async def session():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    async with maker() as s:
        yield s
    await engine.dispose()


@pytest.fixture(autouse=True)
def _fixed_rates(monkeypatch):
    async def fake_ton_usd():
        return 3.0

    async def fake_usd_rub():
        return 90.0

    monkeypatch.setattr(rates, "get_ton_usd", fake_ton_usd)
    monkeypatch.setattr(rates, "get_usd_rub", fake_usd_rub)


@pytest.mark.asyncio
async def test_create_order(session):
    user = await orders_service.get_or_create_user(session, 42, "ivan", "Ivan")
    order = await orders_service.create_order(
        session,
        user=user,
        product_type=ProductType.STARS,
        quantity=100,
        recipient_username="@friend",
    )
    assert order.status == OrderStatus.PENDING
    assert order.recipient_username == "friend"  # нормализован
    assert order.price_ton > 0


@pytest.mark.asyncio
async def test_invalid_recipient(session):
    user = await orders_service.get_or_create_user(session, 42, "ivan", "Ivan")
    with pytest.raises(orders_service.OrderError):
        await orders_service.create_order(
            session,
            user=user,
            product_type=ProductType.STARS,
            quantity=100,
            recipient_username="bad name!",
        )


@pytest.mark.asyncio
async def test_delivery_success(session):
    user = await orders_service.get_or_create_user(session, 42, "ivan", "Ivan")
    order = await orders_service.create_order(
        session,
        user=user,
        product_type=ProductType.STARS,
        quantity=100,
        recipient_username="friend",
    )
    await orders_service.mark_paid(session, order)

    class FakeClient:
        async def dispatch(self, *_args, **_kw):
            return "txhash-123"

    ok = await delivery_service.deliver_order(session, order, client=FakeClient())
    assert ok is True
    assert order.status == OrderStatus.DELIVERED


@pytest.mark.asyncio
async def test_delivery_failure_marks_failed(session):
    user = await orders_service.get_or_create_user(session, 42, "ivan", "Ivan")
    order = await orders_service.create_order(
        session,
        user=user,
        product_type=ProductType.STARS,
        quantity=100,
        recipient_username="friend",
    )
    await orders_service.mark_paid(session, order)

    class FailingClient:
        async def dispatch(self, *_args, **_kw):
            raise RuntimeError("fragment down")

    # ускоряем ретраи
    delivery_service.RETRY_BASE_DELAY = 0
    ok = await delivery_service.deliver_order(session, order, client=FailingClient())
    assert ok is False
    assert order.status == OrderStatus.FAILED
