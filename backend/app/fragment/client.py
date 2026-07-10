"""Клиент Fragment.com для закупки звёзд и Premium и доставки на @username.

Fragment не имеет официального публичного API. Используется внутренний JSON-API,
который вызывает сам сайт (метод `?hash=...` + авторизационные cookie). Поток
покупки звёзд:

    1) searchStarsRecipient   — найти получателя по @username
    2) initBuyStarsRequest    — инициировать заявку, получить req_id
    3) getBuyStarsLink        — получить транзакцию(и) TON для подписи
    4) подписать кошельком владельца и отправить в блокчейн

Для Premium методы аналогичны (searchPremiumGiftRecipient / initGiftPremiumRequest
/ getGiftPremiumLink).

ВАЖНО (owner): эндпоинты и имена полей Fragment периодически меняются. Перед
боевым запуском сверь актуальные запросы через DevTools (см. docs/SETUP_OWNER.md).
Без FRAGMENT_HASH и FRAGMENT_COOKIE клиент работать не будет — это нормально для
MVP: до подключения доставка ставит заказ в очередь и уведомляет владельца.
"""
from __future__ import annotations

import httpx

from app.config import get_settings
from app.db.models import ProductType
from app.fragment.wallet import TonWallet

API_URL = "https://fragment.com/api"


class FragmentNotConfigured(Exception):
    """Сессия Fragment не настроена владельцем."""


class FragmentError(Exception):
    """Ошибка при обращении к Fragment."""


class FragmentClient:
    def __init__(self, wallet: TonWallet | None = None) -> None:
        self.settings = get_settings()
        self.wallet = wallet or TonWallet()

    @property
    def configured(self) -> bool:
        return bool(self.settings.fragment_hash and self.settings.fragment_cookie)

    def _require_config(self) -> None:
        if not self.configured:
            raise FragmentNotConfigured(
                "Fragment не подключён: задайте FRAGMENT_HASH и FRAGMENT_COOKIE."
            )

    def _headers(self) -> dict[str, str]:
        return {
            "Cookie": self.settings.fragment_cookie,
            "X-Requested-With": "XMLHttpRequest",
            "User-Agent": "Mozilla/5.0",
            "Origin": "https://fragment.com",
            "Referer": "https://fragment.com/",
        }

    async def _call(self, data: dict) -> dict:
        self._require_config()
        params = {"hash": self.settings.fragment_hash}
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                API_URL, params=params, data=data, headers=self._headers()
            )
            if resp.status_code != 200:
                raise FragmentError(f"Fragment HTTP {resp.status_code}: {resp.text[:200]}")
            payload = resp.json()
        if isinstance(payload, dict) and payload.get("error"):
            raise FragmentError(str(payload["error"]))
        return payload

    # ---- Stars --------------------------------------------------------------

    async def buy_stars(self, username: str, quantity: int) -> str:
        """Купить и отправить `quantity` звёзд на @username. Возвращает tx-хэш."""
        recipient = await self._search_stars_recipient(username, quantity)
        req_id = await self._init_buy_stars(recipient, quantity)
        messages = await self._get_buy_stars_link(req_id)
        return await self.wallet.send_messages(messages)

    async def _search_stars_recipient(self, username: str, quantity: int) -> str:
        data = await self._call(
            {
                "query": username,
                "quantity": quantity,
                "method": "searchStarsRecipient",
            }
        )
        recipient = data.get("found", {}).get("recipient")
        if not recipient:
            raise FragmentError(f"Получатель @{username} не найден на Fragment")
        return recipient

    async def _init_buy_stars(self, recipient: str, quantity: int) -> str:
        data = await self._call(
            {
                "recipient": recipient,
                "quantity": quantity,
                "method": "initBuyStarsRequest",
            }
        )
        req_id = data.get("req_id")
        if not req_id:
            raise FragmentError("Fragment не вернул req_id для покупки звёзд")
        return req_id

    async def _get_buy_stars_link(self, req_id: str) -> list[dict]:
        data = await self._call(
            {
                "id": req_id,
                "show_sender": 0,
                "method": "getBuyStarsLink",
            }
        )
        return self._extract_messages(data)

    # ---- Premium ------------------------------------------------------------

    async def buy_premium(self, username: str, months: int) -> str:
        """Подарить Premium на `months` месяцев на @username. Возвращает tx-хэш."""
        recipient = await self._search_premium_recipient(username, months)
        req_id = await self._init_gift_premium(recipient, months)
        messages = await self._get_gift_premium_link(req_id)
        return await self.wallet.send_messages(messages)

    async def _search_premium_recipient(self, username: str, months: int) -> str:
        data = await self._call(
            {
                "query": username,
                "months": months,
                "method": "searchPremiumGiftRecipient",
            }
        )
        recipient = data.get("found", {}).get("recipient")
        if not recipient:
            raise FragmentError(f"Получатель @{username} не найден на Fragment")
        return recipient

    async def _init_gift_premium(self, recipient: str, months: int) -> str:
        data = await self._call(
            {
                "recipient": recipient,
                "months": months,
                "method": "initGiftPremiumRequest",
            }
        )
        req_id = data.get("req_id")
        if not req_id:
            raise FragmentError("Fragment не вернул req_id для Premium")
        return req_id

    async def _get_gift_premium_link(self, req_id: str) -> list[dict]:
        data = await self._call(
            {
                "id": req_id,
                "method": "getGiftPremiumLink",
            }
        )
        return self._extract_messages(data)

    # ---- Общее --------------------------------------------------------------

    @staticmethod
    def _extract_messages(data: dict) -> list[dict]:
        """Достать массив TON-сообщений из ответа Fragment (формат TON Connect)."""
        tx = data.get("transaction") or data.get("tx") or {}
        messages = tx.get("messages") or data.get("messages")
        if not messages:
            raise FragmentError("Fragment не вернул транзакцию для подписи")
        normalized: list[dict] = []
        for m in messages:
            normalized.append(
                {
                    "address": m.get("address") or m.get("to"),
                    "amount": m.get("amount"),
                    "payload": m.get("payload"),
                }
            )
        return normalized

    async def dispatch(self, product_type: ProductType, username: str, quantity: int) -> str:
        if product_type == ProductType.STARS:
            return await self.buy_stars(username, quantity)
        return await self.buy_premium(username, quantity)
