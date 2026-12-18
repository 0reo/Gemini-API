from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from typing import Any

from ..client import GeminiClient
from .session_gate import ServiceBusyError, SessionGate


@dataclass
class SessionWorker:
    """One cookie-cloned GeminiClient with its own single-flight gate."""

    index: int
    client: GeminiClient
    gate: SessionGate

    def status(self) -> dict[str, Any]:
        return {"index": self.index, **self.gate.status()}


@dataclass
class SessionPool:
    """Pool of same-account workers; acquire any free slot or raise ServiceBusyError."""

    workers: list[SessionWorker]
    retry_after: int = 5
    _rr: int = field(default=0, repr=False)

    @property
    def capacity(self) -> int:
        return len(self.workers)

    @property
    def primary(self) -> SessionWorker:
        return self.workers[0]

    def in_use(self) -> int:
        return sum(1 for w in self.workers if w.gate.is_busy())

    def all_busy(self) -> bool:
        return self.in_use() >= self.capacity

    def is_idle(self) -> bool:
        """True when no worker holds a gate (safe to refresh/reclone the pool)."""
        return self.in_use() == 0

    def any_stuck(self, max_seconds: float, *, client_running: bool) -> bool:
        return any(
            w.gate.is_stuck(max_seconds, client_running=w.client._running)
            for w in self.workers
        )

    def status(self) -> dict[str, Any]:
        in_use = self.in_use()
        return {
            "state": "generating" if in_use else "ready",
            "capacity": self.capacity,
            "in_use": in_use,
            "workers": [w.status() for w in self.workers],
        }

    def is_busy(self) -> bool:
        """True when no free worker remains (pool saturated)."""
        return self.all_busy()

    def is_stuck(self, max_seconds: float, *, client_running: bool = True) -> bool:
        return any(
            w.gate.is_stuck(max_seconds, client_running=w.client._running)
            for w in self.workers
        )

    async def _claim(
        self, label: str, *, wait: bool
    ) -> tuple[SessionWorker, Any]:
        """Acquire a free worker gate; return (worker, open async context manager)."""
        while True:
            n = self.capacity
            start = self._rr % n
            self._rr = start + 1
            for offset in range(n):
                worker = self.workers[(start + offset) % n]
                cm = worker.gate.acquire(label, wait=False)
                try:
                    await cm.__aenter__()
                    return worker, cm
                except ServiceBusyError:
                    continue
            if not wait:
                raise ServiceBusyError(self.retry_after)
            await asyncio.sleep(0.05)

    @asynccontextmanager
    async def acquire(self, label: str, *, wait: bool = False):
        worker, cm = await self._claim(label, wait=wait)
        try:
            yield worker
        finally:
            await cm.__aexit__(None, None, None)
