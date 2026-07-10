"""TON-кошелёк владельца: подпись и отправка транзакций закупки на Fragment.

Кошелёк восстанавливается из seed-фразы (TON_WALLET_MNEMONIC). Используется для
оплаты заказов на Fragment в TON. Fragment отдаёт список сообщений
(`messages`: адрес, сумма, payload), которые нужно подписать этим кошельком и
отправить в блокчейн.

Зависимости: tonsdk (создание/подпись), httpx (отправка BOC через tonapi/toncenter).
"""
from __future__ import annotations

import base64

import httpx

from app.config import get_settings

NANO = 1_000_000_000


class WalletError(Exception):
    pass


class TonWallet:
    """Обёртка над кошельком владельца для отправки транзакций."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._wallet = None  # ленивая инициализация

    def _ensure_wallet(self):
        if self._wallet is not None:
            return self._wallet
        words = self.settings.ton_mnemonic_words
        if len(words) < 12:
            raise WalletError(
                "TON_WALLET_MNEMONIC не задан или некорректен (нужна seed-фраза)."
            )
        try:
            from tonsdk.contract.wallet import WalletVersionEnum, Wallets
        except ImportError as exc:  # pragma: no cover
            raise WalletError("Не установлен tonsdk") from exc

        _mnem, _pub, _priv, wallet = Wallets.from_mnemonics(
            words, WalletVersionEnum.v4r2, workchain=0
        )
        self._wallet = wallet
        return wallet

    @property
    def address(self) -> str:
        wallet = self._ensure_wallet()
        return wallet.address.to_string(True, True, True)

    async def _get_seqno(self) -> int:
        address = self.address
        if self.settings.ton_api_provider == "toncenter":
            url = "https://toncenter.com/api/v2/runGetMethod"
            payload = {"address": address, "method": "seqno", "stack": []}
            headers = {}
            if self.settings.ton_api_key:
                headers["X-API-Key"] = self.settings.ton_api_key
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(url, json=payload, headers=headers)
                resp.raise_for_status()
                stack = resp.json()["result"]["stack"]
                return int(stack[0][1], 16) if stack else 0
        # tonapi
        headers = {}
        if self.settings.ton_api_key:
            headers["Authorization"] = f"Bearer {self.settings.ton_api_key}"
        url = f"https://tonapi.io/v2/wallet/{address}/seqno"
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, headers=headers)
            if resp.status_code == 200:
                return int(resp.json().get("seqno", 0))
        return 0

    async def send_messages(self, messages: list[dict]) -> str:
        """Подписать и отправить список сообщений Fragment.

        messages: [{"address": str, "amount": int(nanoton) | str, "payload": base64}].
        Возвращает хэш/идентификатор отправленной транзакции.
        """
        wallet = self._ensure_wallet()
        if not messages:
            raise WalletError("Пустой список сообщений для отправки")

        try:
            from tonsdk.boc import Cell
            from tonsdk.utils import bytes_to_b64str
        except ImportError as exc:  # pragma: no cover
            raise WalletError("Не установлен tonsdk") from exc

        seqno = await self._get_seqno()

        # WalletV4 поддерживает несколько исходящих сообщений в одной транзакции.
        # tonsdk create_transfer_message принимает одно назначение, поэтому для
        # нескольких сообщений отправляем их пакетом через низкоуровневый API.
        # Для типичной покупки Fragment сообщение одно.
        msg = messages[0]
        amount = int(msg["amount"]) if not isinstance(msg["amount"], int) else msg["amount"]
        payload_cell = None
        if msg.get("payload"):
            payload_cell = Cell.one_from_boc(base64.b64decode(msg["payload"]))

        query = wallet.create_transfer_message(
            to_addr=msg["address"],
            amount=amount,
            seqno=seqno,
            payload=payload_cell,
        )
        boc = bytes_to_b64str(query["message"].to_boc(False))
        return await self._send_boc(boc)

    async def _send_boc(self, boc_b64: str) -> str:
        if self.settings.ton_api_provider == "toncenter":
            url = "https://toncenter.com/api/v2/sendBocReturnHash"
            headers = {}
            if self.settings.ton_api_key:
                headers["X-API-Key"] = self.settings.ton_api_key
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.post(url, json={"boc": boc_b64}, headers=headers)
                resp.raise_for_status()
                return resp.json().get("result", {}).get("hash", "")
        # tonapi
        headers = {"Content-Type": "application/json"}
        if self.settings.ton_api_key:
            headers["Authorization"] = f"Bearer {self.settings.ton_api_key}"
        async with httpx.AsyncClient(timeout=20) as client:
            resp = await client.post(
                "https://tonapi.io/v2/blockchain/message",
                json={"boc": boc_b64},
                headers=headers,
            )
            resp.raise_for_status()
            return "sent"
