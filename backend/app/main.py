"""Точка входа backend (FastAPI)."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, catalog, orders, payments
from app.config import get_settings
from app.db.session import init_db
from app.watcher import watcher_loop


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    watcher_task = asyncio.create_task(watcher_loop())
    try:
        yield
    finally:
        watcher_task.cancel()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="TG Stars & Premium Shop", lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(catalog.router)
    app.include_router(orders.router)
    app.include_router(payments.router)
    app.include_router(admin.router)

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
