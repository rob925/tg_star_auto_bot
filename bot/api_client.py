"""HTTP-клиент бота к backend API."""
from __future__ import annotations

import httpx

from bot.config import BACKEND_URL, INTERNAL_SECRET


async def get_catalog() -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(f"{BACKEND_URL}/api/catalog")
        resp.raise_for_status()
        return resp.json()


async def admin_stats() -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.get(
            f"{BACKEND_URL}/api/admin/stats",
            headers={"X-Internal-Secret": INTERNAL_SECRET},
        )
        resp.raise_for_status()
        return resp.json()


async def admin_set_markup(markup_pct: float) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{BACKEND_URL}/api/admin/markup",
            json={"markup_pct": markup_pct},
            headers={"X-Internal-Secret": INTERNAL_SECRET},
        )
        resp.raise_for_status()
        return resp.json()


async def admin_retry(order_id: int) -> dict:
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{BACKEND_URL}/api/admin/orders/{order_id}/retry",
            headers={"X-Internal-Secret": INTERNAL_SECRET},
        )
        resp.raise_for_status()
        return resp.json()


async def admin_refund(order_id: int) -> dict:
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            f"{BACKEND_URL}/api/admin/orders/{order_id}/refund",
            headers={"X-Internal-Secret": INTERNAL_SECRET},
        )
        resp.raise_for_status()
        return resp.json()
