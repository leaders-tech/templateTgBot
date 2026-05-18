"""Run a tiny local Telegram Bot API fake for runtime tests.

Edit this file when tests need another Telegram API method.
Do not use it outside tests; it is intentionally small and incomplete.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Callable

from aiohttp import web
from aiohttp.test_utils import unused_port
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer


Predicate = Callable[["TelegramCall"], bool]


@dataclass(frozen=True, slots=True)
class TelegramCall:
    method: str
    payload: dict[str, str]


class FakeTelegramServer:
    """Local HTTP server that implements the small Bot API subset used by tests."""

    def __init__(self, *, token: str = "123456:test-token") -> None:
        self.token = token
        self._app = web.Application()
        self._app.router.add_post(r"/bot{token}/{method}", self._handle_bot_api)
        self._runner: web.AppRunner | None = None
        self._site: web.TCPSite | None = None
        self._base_url: str | None = None
        self._updates: list[dict[str, Any]] = []
        self._calls: list[TelegramCall] = []
        self._next_update_id = 1
        self._next_message_id = 10_000
        self._updates_changed = asyncio.Condition()
        self._calls_changed = asyncio.Condition()

    @property
    def base_url(self) -> str:
        if self._base_url is None:
            raise RuntimeError("FakeTelegramServer.start() must be called first.")
        return self._base_url

    @property
    def calls(self) -> list[TelegramCall]:
        return list(self._calls)

    async def start(self) -> None:
        self._runner = web.AppRunner(self._app)
        await self._runner.setup()
        port = unused_port()
        self._site = web.TCPSite(self._runner, host="127.0.0.1", port=port)
        await self._site.start()
        self._base_url = f"http://127.0.0.1:{port}"

    async def close(self) -> None:
        if self._runner is not None:
            await self._runner.cleanup()

    def make_bot(self) -> Bot:
        api = TelegramAPIServer.from_base(self.base_url)
        session = AiohttpSession(api=api, timeout=0.2)
        return Bot(token=self.token, session=session)

    async def add_message_update(self, text: str, *, chat_id: int = 100, user_id: int = 100) -> dict[str, Any]:
        update = self.build_message_update(
            text,
            update_id=self._next_update_id,
            chat_id=chat_id,
            user_id=user_id,
        )
        self._next_update_id += 1
        async with self._updates_changed:
            self._updates.append(update)
            self._updates_changed.notify_all()
        return update

    def build_message_update(
        self,
        text: str,
        *,
        update_id: int,
        chat_id: int = 100,
        user_id: int = 100,
    ) -> dict[str, Any]:
        return {
            "update_id": update_id,
            "message": {
                "message_id": update_id,
                "date": int(time.time()),
                "chat": {"id": chat_id, "type": "private"},
                "from": {"id": user_id, "is_bot": False, "first_name": "Student"},
                "text": text,
            },
        }

    async def wait_for_call(
        self,
        method: str,
        predicate: Predicate | None = None,
        *,
        timeout: float = 2.0,
    ) -> TelegramCall:
        predicate = predicate or (lambda _call: True)

        async def _wait() -> TelegramCall:
            while True:
                async with self._calls_changed:
                    for call in self._calls:
                        if call.method == method and predicate(call):
                            return call
                    await self._calls_changed.wait()

        return await asyncio.wait_for(_wait(), timeout=timeout)

    async def wait_for_send_message(self, text_part: str, *, timeout: float = 2.0) -> TelegramCall:
        return await self.wait_for_call(
            "sendMessage",
            lambda call: text_part in call.payload.get("text", ""),
            timeout=timeout,
        )

    def calls_for(self, method: str) -> list[TelegramCall]:
        return [call for call in self._calls if call.method == method]

    async def _handle_bot_api(self, request: web.Request) -> web.Response:
        method = request.match_info["method"]
        payload = await self._read_payload(request)
        await self._record_call(TelegramCall(method=method, payload=payload))

        if method == "getMe":
            return self._ok(
                {
                    "id": 123456,
                    "is_bot": True,
                    "first_name": "Template Test Bot",
                    "username": "template_test_bot",
                }
            )
        if method == "deleteWebhook":
            return self._ok(True)
        if method == "setWebhook":
            return self._ok(True)
        if method == "getUpdates":
            return self._ok(await self._get_updates(payload))
        if method == "sendMessage":
            return self._ok(self._message_result(payload))
        return self._ok(True)

    async def _read_payload(self, request: web.Request) -> dict[str, str]:
        form = await request.post()
        return {key: str(value) for key, value in form.items()}

    async def _record_call(self, call: TelegramCall) -> None:
        async with self._calls_changed:
            self._calls.append(call)
            self._calls_changed.notify_all()

    async def _get_updates(self, payload: dict[str, str]) -> list[dict[str, Any]]:
        offset = int(payload.get("offset") or 0)
        limit = int(payload.get("limit") or 100)
        deadline = asyncio.get_running_loop().time() + 0.05

        while True:
            available = [update for update in self._updates if update["update_id"] >= offset]
            if available:
                return available[:limit]
            remaining = deadline - asyncio.get_running_loop().time()
            if remaining <= 0:
                return []
            async with self._updates_changed:
                try:
                    await asyncio.wait_for(self._updates_changed.wait(), timeout=remaining)
                except TimeoutError:
                    return []

    def _message_result(self, payload: dict[str, str]) -> dict[str, Any]:
        self._next_message_id += 1
        return {
            "message_id": self._next_message_id,
            "date": int(time.time()),
            "chat": {"id": int(payload["chat_id"]), "type": "private"},
            "text": payload.get("text", ""),
        }

    def _ok(self, result: Any) -> web.Response:
        return web.json_response({"ok": True, "result": result})
