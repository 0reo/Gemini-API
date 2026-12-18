from __future__ import annotations

import asyncio
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field


class ServiceBusyError(Exception):
    """Raised when the single Gemini session is already serving a request."""

    def __init__(self, retry_after: int = 5):
        self.retry_after = retry_after
        super().__init__(f"Server busy; retry after {retry_after}s")


@dataclass
class SessionGate:
    """Non-blocking gate for one in-flight Gemini session operation."""

    retry_after: int = 5
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _holder: str | None = None
    _started_at: float | None = None
    _cancel: asyncio.Event = field(default_factory=asyncio.Event)
    _active_task: asyncio.Task | None = field(default=None, repr=False)

    def status(self) -> dict:
        if not self._lock.locked():
            return {"state": "ready"}
        elapsed = round(time.time() - self._started_at, 1) if self._started_at else 0
        return {
            "state": "generating",
            "holder": self._holder,
            "since": self._started_at,
            "elapsed_s": elapsed,
        }

    def is_busy(self) -> bool:
        return self._lock.locked()

    def is_stuck(self, max_seconds: float, *, client_running: bool = True) -> bool:
        if not self._lock.locked() or self._started_at is None:
            return False
        elapsed = time.time() - self._started_at
        if elapsed > max_seconds:
            return True
        if not client_running and elapsed > 10:
            return True
        return False

    def request_cancel(self) -> None:
        self._cancel.set()

    def clear_cancel(self) -> None:
        self._cancel.clear()

    async def wait_cancelled(self) -> None:
        await self._cancel.wait()

    @asynccontextmanager
    async def acquire(self, label: str, *, wait: bool = False):
        if wait:
            await self._lock.acquire()
        else:
            if self._lock.locked():
                raise ServiceBusyError(self.retry_after)
            await self._lock.acquire()

        self._holder = label
        self._started_at = time.time()
        self.clear_cancel()
        self._active_task = asyncio.current_task()
        try:
            yield self
        finally:
            self._active_task = None
            self._holder = None
            self._started_at = None
            if self._lock.locked():
                self._lock.release()

    async def force_release(self) -> None:
        """Cancel the active task and release the gate (session heal only)."""
        self.request_cancel()
        task = self._active_task
        if task is not None and not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        if self._lock.locked():
            self._holder = None
            self._started_at = None
            self._active_task = None
            self._lock.release()
