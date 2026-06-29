"""Tests for session gate and server hardening."""

from __future__ import annotations

import asyncio
import time
from unittest.mock import AsyncMock, MagicMock

import pytest

from gemini_webapi.constants import AccountStatus
from gemini_webapi.server.openai_api import handle_chat_completions, health_payload
from gemini_webapi.server.session_gate import ServiceBusyError, SessionGate
from tests.test_openai_api import _runtime


def test_gate_rejects_second_acquire():
    async def run():
        gate = SessionGate(retry_after=3)
        async with gate.acquire("first", wait=False):
            with pytest.raises(ServiceBusyError) as exc:
                async with gate.acquire("second", wait=False):
                    pass
            assert exc.value.retry_after == 3

    asyncio.run(run())


def test_gate_force_release_allows_reacquire():
    async def run():
        gate = SessionGate()

        async def holder():
            async with gate.acquire("stuck", wait=False):
                await asyncio.sleep(10)

        task = asyncio.create_task(holder())
        await asyncio.sleep(0.05)
        assert gate.is_busy()
        await gate.force_release()
        with pytest.raises(asyncio.CancelledError):
            await task
        async with gate.acquire("after-heal", wait=False):
            pass

    asyncio.run(run())


def test_health_ready():
    runtime = _runtime()
    payload, code = health_payload(runtime)
    assert code == 200
    assert payload["status"] == "ready"


def test_health_unauthenticated():
    runtime = _runtime()
    runtime.client.account_status = AccountStatus.UNAUTHENTICATED
    payload, code = health_payload(runtime)
    assert code == 503
    assert payload["status"] == "unauthenticated"
    assert payload["account_status"] == "UNAUTHENTICATED"


def test_handle_chat_completions_fails_fast_when_unauthenticated():
    async def run():
        client = MagicMock()
        client.account_status = AccountStatus.UNAUTHENTICATED
        client._running = True
        client.close = AsyncMock()
        client.init = AsyncMock()
        runtime = _runtime(client)
        runtime.client.account_status = AccountStatus.UNAUTHENTICATED
        runtime.try_refresh_auth = AsyncMock(return_value=False)

        response = await handle_chat_completions(
            runtime,
            {"messages": [{"role": "user", "content": "Hi"}]},
        )
        assert response.status_code == 401

    asyncio.run(run())


def test_health_stuck_when_client_dead():
    async def run():
        runtime = _runtime()

        async def holder():
            async with runtime.gate.acquire("stuck", wait=False):
                runtime.client._running = False
                await asyncio.sleep(30)

        task = asyncio.create_task(holder())
        await asyncio.sleep(0.01)
        runtime.gate._started_at = time.time() - 11
        payload, code = health_payload(runtime)
        assert payload["status"] == "stuck"
        assert code == 503
        await runtime.gate.force_release()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())


def test_handle_chat_completions_returns_503_when_busy():
    async def run():
        runtime = _runtime()

        async def holder():
            async with runtime.gate.acquire("busy", wait=False):
                await asyncio.sleep(10)

        task = asyncio.create_task(holder())
        await asyncio.sleep(0.01)
        response = await handle_chat_completions(
            runtime,
            {"messages": [{"role": "user", "content": "Hi"}]},
        )
        assert response.status_code == 503
        assert response.headers.get("retry-after") == "5"
        await runtime.gate.force_release()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(run())
