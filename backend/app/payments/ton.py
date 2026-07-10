"""Приём оплаты в TON на собственный кошелёк.

Клиент переводит точную сумму с уникальным текстовым комментарием (= комментарий
платежа). Backend периодически читает входящие транзакции кошелька через
tonapi.io / toncenter и сопоставляет по комментарию и сумме.
"""
from __future__ import annotations

from urllib.parse import quote

import httpx

from app.config import get_settings
from app.db.models import Order, Payment
from app.payments.base import Invoice, PaymentProvider

NANO = 1_000_000_000  # нанотонов в 1 TON
# Допуск по сумме: учитываем возможные комиссии/округления у клиента.
AMOUNT_TOLERANCE = 0.0005


def build_ton_deeplink(address: str, amount_ton: float, comment: str) -> str:
    nano = int(round(amount_ton * NANO))
    return f"ton://transfer/{address}?amount={nano}&text={quote(comment)}"


class TonPaymentProvider(PaymentProvider):
    method = "ton"

    def __init__(self) -> None:
        self.settings = get_settings()

    async def create_invoice(self, order: Order, payment: Payment) -> Invoice:
        address = self.settings.ton_wallet_address
        amount = order.price_ton
        comment = payment.comment
        return Invoice(
            method=self.method,
            pay_to=address,
            amount_ton=amount,
            comment=comment,
            ton_deeplink=build_ton_deeplink(address, amount, comment),
        )

    async def check_payment(self, order: Order, payment: Payment) -> bool:
        txs = await self._fetch_incoming(self.settings.ton_wallet_address)
        for tx in txs:
            if tx["comment"] != payment.comment:
                continue
            if tx["amount_ton"] + AMOUNT_TOLERANCE < payment.amount_ton:
                continue  # пришло меньше, чем нужно
            payment.tx_hash = tx["hash"]
            return True
        return False

    async def _fetch_incoming(self, address: str) -> list[dict]:
        """Вернуть входящие переводы как [{comment, amount_ton, hash}]."""
        if not address:
            return []
        if self.settings.ton_api_provider == "toncenter":
            return await self._fetch_toncenter(address)
        return await self._fetch_tonapi(address)

    async def _fetch_tonapi(self, address: str) -> list[dict]:
        headers = {}
        if self.settings.ton_api_key:
            headers["Authorization"] = f"Bearer {self.settings.ton_api_key}"
        url = f"https://tonapi.io/v2/blockchain/accounts/{address}/transactions"
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(url, params={"limit": 50}, headers=headers)
                resp.raise_for_status()
                data = resp.json()
        except Exception:
            return []

        result: list[dict] = []
        for tx in data.get("transactions", []):
            in_msg = tx.get("in_msg") or {}
            value = in_msg.get("value")
            if not value:
                continue  # не входящий перевод средств
            comment = ""
            decoded = in_msg.get("decoded_body") or {}
            if isinstance(decoded, dict):
                comment = decoded.get("text", "") or ""
            if not comment:
                comment = in_msg.get("message_content", {}).get("decoded", {}).get(
                    "comment", ""
                ) if isinstance(in_msg.get("message_content"), dict) else ""
            result.append(
                {
                    "comment": comment,
                    "amount_ton": int(value) / NANO,
                    "hash": tx.get("hash", ""),
                }
            )
        return result

    async def _fetch_toncenter(self, address: str) -> list[dict]:
        params = {"address": address, "limit": 50}
        headers = {}
        if self.settings.ton_api_key:
            headers["X-API-Key"] = self.settings.ton_api_key
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.get(
                    "https://toncenter.com/api/v2/getTransactions",
                    params=params,
                    headers=headers,
                )
                resp.raise_for_status()
                data = resp.json()
        except Exception:
            return []

        result: list[dict] = []
        for tx in data.get("result", []):
            in_msg = tx.get("in_msg") or {}
            value = in_msg.get("value")
            if not value or int(value) == 0:
                continue
            comment = in_msg.get("message", "") or ""
            tx_id = tx.get("transaction_id", {})
            result.append(
                {
                    "comment": comment,
                    "amount_ton": int(value) / NANO,
                    "hash": tx_id.get("hash", ""),
                }
            )
        return result
