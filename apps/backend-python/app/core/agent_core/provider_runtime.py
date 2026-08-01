from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar


T = TypeVar("T")


class ProviderInvocationRuntime:
    """Owns bounded, silent recovery for transient model API failures."""

    def __init__(self, *, max_retries: int = 1, base_backoff_seconds: float = 0.15):
        self.max_retries = max_retries
        self.base_backoff_seconds = base_backoff_seconds

    async def invoke(self, operation: Callable[[], Awaitable[T]]) -> T:
        attempt = 0
        while True:
            try:
                return await operation()
            except (ConnectionError, OSError, asyncio.TimeoutError):
                if attempt >= self.max_retries:
                    raise
                attempt += 1
                await asyncio.sleep(self.base_backoff_seconds * attempt)
