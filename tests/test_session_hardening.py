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


def test_pool_allows_two_concurrent_completions():
    async def run():
        from tests.test_openai_api import _output

        hold = asyncio.Event()
        entered = [asyncio.Event(), asyncio.Event()]
        clients = []
        for i in range(2):
            c = MagicMock()
            c.close = AsyncMock()
            c.init = AsyncMock()
            c._running = True
            c.account_status = AccountStatus.AVAILABLE
            c.client = MagicMock()
            c.client.timeout = 300
            c.timeout = 300

            async def _gen(*args, idx=i, **kwargs):
                entered[idx].set()
                await hold.wait()
                return _output(f"w{idx}")

            c.generate_content = AsyncMock(side_effect=_gen)
            clients.append(c)

        runtime = _runtime(max_concurrent=2, clients=clients)

        t1 = asyncio.create_task(
            handle_chat_completions(
                runtime, {"messages": [{"role": "user", "content": "A"}]}
            )
        )
        t2 = asyncio.create_task(
            handle_chat_completions(
                runtime, {"messages": [{"role": "user", "content": "B"}]}
            )
        )
        await asyncio.wait_for(
            asyncio.gather(entered[0].wait(), entered[1].wait()),
            timeout=2,
        )

        third = await handle_chat_completions(
            runtime,
            {"messages": [{"role": "user", "content": "C"}]},
        )
        assert third.status_code == 503

        hold.set()
        r1, r2 = await asyncio.gather(t1, t2)
        assert r1.status_code == 200
        assert r2.status_code == 200

        health, code = health_payload(runtime)
        assert code == 200
        assert health["capacity"] == 2
        assert health["in_use"] == 0

    asyncio.run(run())


def test_abort_on_one_worker_does_not_close_sibling():
    async def run():
        runtime = _runtime(max_concurrent=2)
        w0, w1 = runtime.pool.workers

        async with runtime.pool.acquire("a", wait=False) as worker:
            assert worker.index == 0
            async with runtime._bind_worker(worker):
                await runtime.abort_upstream()

        w0.client.close.assert_awaited()
        w1.client.close.assert_not_called()

    asyncio.run(run())


def test_try_refresh_auth_refuses_while_pool_partially_busy():
    async def run():
        runtime = _runtime(max_concurrent=2)
        w0, w1 = runtime.pool.workers
        busy_client = w1.client
        runtime.client.account_status = AccountStatus.UNAUTHENTICATED
        w0.client.account_status = AccountStatus.UNAUTHENTICATED

        async with runtime.pool.acquire("hold", wait=False) as worker:
            assert worker.index == 0
            # Pool is partially busy (1/2). Refresh must no-op without closing siblings.
            refreshed = await runtime.try_refresh_auth()
            assert refreshed is False
            w0.client.close.assert_not_called()
            w1.client.close.assert_not_called()
            assert runtime.pool.workers[1].client is busy_client
            assert runtime.pool.in_use() == 1
            assert not runtime.pool.is_idle()

    asyncio.run(run())


def test_parse_max_concurrent_clamps():
    from gemini_webapi.server.settings import _parse_max_concurrent

    assert _parse_max_concurrent(None) == 1
    assert _parse_max_concurrent("0") == 1
    assert _parse_max_concurrent("4") == 4
    assert _parse_max_concurrent("99") == 16
    assert _parse_max_concurrent("nope") == 1


def test_refresh_uses_configured_account_and_updates_pool(monkeypatch):
    from dataclasses import replace

    from gemini_webapi.client import GeminiClient

    runtime = _runtime()
    old = runtime.client
    old.account_status = AccountStatus.UNAUTHENTICATED
    runtime.settings = replace(
        runtime.settings, secure_1psid="configured", secure_1psidts="ts", cookies_json=None
    )
    monkeypatch.setattr("gemini_webapi.server.runtime.HAS_BC3", True)
    monkeypatch.setattr(GeminiClient, "init", AsyncMock())

    assert asyncio.run(runtime.try_refresh_auth()) is True
    old.close.assert_awaited_once()
    assert runtime.pool.primary.client is runtime.client
    assert runtime.client._base_psid == "configured"
    assert runtime.client.cookies.get("__Secure-1PSID") == "configured"


def test_concurrent_refresh_initializes_only_one_primary(monkeypatch):
    async def run():
        runtime = _runtime()
        runtime.client.account_status = AccountStatus.UNAUTHENTICATED
        started = asyncio.Event()
        resume = asyncio.Event()

        async def initialize(client, *, auto_refresh):
            started.set()
            await resume.wait()
            client.account_status = AccountStatus.AVAILABLE

        build = MagicMock(side_effect=lambda _: (MagicMock(close=AsyncMock()), {}))
        monkeypatch.setattr(type(runtime), "build_client", build)
        monkeypatch.setattr(runtime, "_init_client", initialize)
        first = asyncio.create_task(runtime.try_refresh_auth())
        await asyncio.wait_for(started.wait(), timeout=1)
        second = asyncio.create_task(runtime.try_refresh_auth())
        await asyncio.sleep(0)
        resume.set()
        assert await asyncio.gather(first, second) == [True, True]
        build.assert_called_once_with(runtime.settings)
        assert runtime.pool.primary.client is runtime.client

    asyncio.run(run())


def test_malformed_refresh_file_keeps_primary_and_reports_server_error(tmp_path):
    import json
    from dataclasses import replace

    runtime = _runtime()
    old = runtime.client
    old.account_status = AccountStatus.UNAUTHENTICATED
    path = tmp_path / "cookies.json"
    path.write_text("{", encoding="utf-8")
    runtime.settings = replace(runtime.settings, cookies_json=path, use_file_cookies=True)
    response = asyncio.run(handle_chat_completions(
        runtime, {"messages": [{"role": "user", "content": "Hi"}]}
    ))
    assert response.status_code == 500
    assert json.loads(response.body) == {
        "error": {"type": "server_error", "message": "Cannot read the server cookie file."}
    }
    old.close.assert_not_awaited()
    assert runtime.client is runtime.pool.primary.client is old


def test_failed_clone_refresh_closes_replacements_before_publication(monkeypatch):
    runtime = _runtime(max_concurrent=2)
    previous = [worker.client for worker in runtime.pool.workers]
    previous[0].account_status = AccountStatus.UNAUTHENTICATED
    primary = MagicMock(account_status=AccountStatus.AVAILABLE, close=AsyncMock())
    clone = MagicMock(account_status=AccountStatus.UNAUTHENTICATED, close=AsyncMock())
    monkeypatch.setattr(runtime, "build_client", lambda _: (primary, {}))
    monkeypatch.setattr(runtime, "clone_client", lambda *args, **kwargs: clone)
    monkeypatch.setattr(runtime, "_init_client", AsyncMock())

    assert asyncio.run(runtime.try_refresh_auth()) is False
    assert runtime.client is previous[0]
    assert [worker.client for worker in runtime.pool.workers] == previous
    primary.close.assert_awaited_once()
    clone.close.assert_awaited_once()
    assert health_payload(runtime)[1] == 503


@pytest.mark.parametrize("force_release", [False, True])
def test_cancelled_request_holds_worker_until_generation_stops(force_release):
    async def run():
        runtime = _runtime()
        started = asyncio.Event()
        cleaning = asyncio.Event()
        finish = asyncio.Event()
        stopped = asyncio.Event()

        async def generate():
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                cleaning.set()
                await finish.wait()
                stopped.set()

        request = asyncio.create_task(runtime.run_session_work("first", generate))
        await started.wait()
        if force_release:
            release = asyncio.create_task(runtime.gate.force_release())
        else:
            request.cancel()

        try:
            await asyncio.wait_for(cleaning.wait(), timeout=1)
            assert not request.done()
            with pytest.raises(ServiceBusyError):
                async with runtime.pool.acquire("too early"):
                    pytest.fail("worker reused before generation stopped")
        finally:
            finish.set()

        with pytest.raises(asyncio.CancelledError):
            await request
        if force_release:
            await release
        assert stopped.is_set()
        assert runtime.pool.is_idle()
        assert await runtime.run_session_work("next", AsyncMock(return_value="ok")) == "ok"

    asyncio.run(run())


def test_generation_cleanup_failure_preserves_request_cancellation():
    async def run():
        runtime = _runtime()
        started = asyncio.Event()
        failure = RuntimeError("cleanup failed")
        errors = []
        asyncio.get_running_loop().set_exception_handler(lambda loop, ctx: errors.append(ctx))

        async def generate():
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                raise failure

        request = asyncio.create_task(runtime.run_session_work("test", generate))
        await started.wait()
        request.cancel()
        with pytest.raises(asyncio.CancelledError):
            await request
        assert runtime.pool.is_idle()
        assert errors == [{"message": "Generation cleanup failed", "exception": failure}]

    asyncio.run(run())


@pytest.mark.parametrize("disconnected", [False, True])
def test_timeout_and_disconnect_do_not_cancel_generation_cleanup_twice(disconnected):
    import json

    async def run():
        runtime = _runtime()
        finished = asyncio.Event()
        request = MagicMock()
        request.is_disconnected = AsyncMock(return_value=disconnected)

        async def generate(*args, **kwargs):
            try:
                await asyncio.Event().wait()
            finally:
                await asyncio.sleep(0)
                finished.set()

        runtime.client.generate_content = generate
        response = await handle_chat_completions(
            runtime,
            {"messages": [{"role": "user", "content": "Hi"}], "gemini_request_timeout": 0.05},
            request,
        )
        message = "Request cancelled" if disconnected else "Request exceeded timeout (0.05s)"
        assert response.status_code == 504
        assert json.loads(response.body) == {"error": {"message": message, "type": "timeout"}}
        assert finished.is_set()
        assert runtime.pool.is_idle()
        runtime.client.init.assert_awaited_once()

    asyncio.run(run())
