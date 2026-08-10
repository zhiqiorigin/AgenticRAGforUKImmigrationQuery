"""One in-process owner per active Agent run.

Redis owns replay across process restarts; this registry prevents a reconnect
from starting a duplicate model/tool execution while the original worker lives.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable

from app.core.agent_core.runtime.events import AgentRunEventEmitter


class ActiveRunRegistry:
    def __init__(self):
        self._runs: dict[str, tuple[AgentRunEventEmitter, asyncio.Task[None]]] = {}
        self._lock = asyncio.Lock()

    async def get_or_start(
        self,
        *,
        run_id: str,
        create: Callable[[AgentRunEventEmitter], Awaitable[None]],
        emitter_factory: Callable[[], AgentRunEventEmitter],
    ) -> tuple[AgentRunEventEmitter, bool]:
        async with self._lock:
            active = self._runs.get(run_id)
            if active is not None and not active[1].done():
                return active[0], False
            emitter = emitter_factory()
            task = asyncio.create_task(create(emitter), name=f"agent-run:{run_id}")
            self._runs[run_id] = (emitter, task)
            task.add_done_callback(lambda completed: self._remove_if_current(run_id, completed))
            return emitter, True

    def _remove_if_current(self, run_id: str, completed: asyncio.Task[None]) -> None:
        current = self._runs.get(run_id)
        if current is not None and current[1] is completed:
            self._runs.pop(run_id, None)


_ACTIVE_RUN_REGISTRY = ActiveRunRegistry()


def get_active_run_registry() -> ActiveRunRegistry:
    return _ACTIVE_RUN_REGISTRY
