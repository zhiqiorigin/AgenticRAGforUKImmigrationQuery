from __future__ import annotations

from dataclasses import dataclass
from threading import Lock

from app.core.agent_core.context import ContextEnvelopeV1


@dataclass(frozen=True)
class RunCheckpoint:
    run_id: str
    context: dict
    prompt_version: str
    tool_catalog_version: str
    provider_version: str
    skill_versions: tuple[str, ...] = ()


class CheckpointVersionError(RuntimeError):
    pass


class InMemoryCheckpointStore:
    """Process-local checkpoint adapter; replaceable by a durable store."""

    def __init__(self):
        self._items: dict[str, RunCheckpoint] = {}
        self._lock = Lock()

    def save(
        self,
        envelope: ContextEnvelopeV1,
        *,
        prompt_version: str,
        tool_catalog_version: str,
        provider_version: str,
        skill_versions: tuple[str, ...] = (),
    ) -> None:
        checkpoint = RunCheckpoint(
            run_id=envelope.run_id,
            context=envelope.model_dump(mode="json"),
            prompt_version=prompt_version,
            tool_catalog_version=tool_catalog_version,
            provider_version=provider_version,
            skill_versions=skill_versions,
        )
        with self._lock:
            self._items[envelope.run_id] = checkpoint

    def load(
        self,
        run_id: str,
        *,
        prompt_version: str,
        tool_catalog_version: str,
        provider_version: str,
        skill_versions: tuple[str, ...] = (),
    ) -> ContextEnvelopeV1 | None:
        with self._lock:
            checkpoint = self._items.get(run_id)
        if checkpoint is None:
            return None
        actual = (
            checkpoint.prompt_version,
            checkpoint.tool_catalog_version,
            checkpoint.provider_version,
            checkpoint.skill_versions,
        )
        expected = (
            prompt_version,
            tool_catalog_version,
            provider_version,
            skill_versions,
        )
        if actual != expected:
            raise CheckpointVersionError("Checkpoint runtime versions are incompatible")
        return ContextEnvelopeV1.model_validate(checkpoint.context)
