"""Short-lived, replayable Redis persistence for Agent runs.

Redis is deliberately limited to public stream events and resumable run context.
Final messages, proposals, and audits remain owned by PostgreSQL.
"""

from __future__ import annotations

import json
from typing import Any

from app.core.agent_core.checkpoint import CheckpointVersionError, RunCheckpoint
from app.core.agent_core.context import ContextEnvelopeV1
from app.schemas.agent_events import PublicAgentEvent, parse_public_agent_event_payload, public_agent_event_payload


class RedisRunCheckpointStore:
    def __init__(self, client, *, ttl_seconds: int, prefix: str = "agent:run"):
        self._client = client
        self._ttl_seconds = ttl_seconds
        self._prefix = prefix

    def _key(self, run_id: str) -> str:
        return f"{self._prefix}:{run_id}:context"

    def save(
        self,
        envelope: ContextEnvelopeV1,
        *,
        prompt_version: str,
        tool_catalog_version: str,
        provider_version: str,
        skill_versions: tuple[str, ...] = (),
    ) -> None:
        payload = {
            "run_id": envelope.run_id,
            "context": envelope.model_dump(mode="json"),
            "prompt_version": prompt_version,
            "tool_catalog_version": tool_catalog_version,
            "provider_version": provider_version,
            "skill_versions": list(skill_versions),
        }
        self._client.set(self._key(envelope.run_id), json.dumps(payload, ensure_ascii=False), ex=self._ttl_seconds)

    def load(
        self,
        run_id: str,
        *,
        prompt_version: str,
        tool_catalog_version: str,
        provider_version: str,
        skill_versions: tuple[str, ...] = (),
    ) -> ContextEnvelopeV1 | None:
        raw = self._client.get(self._key(run_id))
        if raw is None:
            return None
        payload = json.loads(raw)
        checkpoint = RunCheckpoint(
            run_id=str(payload["run_id"]),
            context=dict(payload["context"]),
            prompt_version=str(payload["prompt_version"]),
            tool_catalog_version=str(payload["tool_catalog_version"]),
            provider_version=str(payload["provider_version"]),
            skill_versions=tuple(payload.get("skill_versions", [])),
        )
        actual = (
            checkpoint.prompt_version,
            checkpoint.tool_catalog_version,
            checkpoint.provider_version,
            checkpoint.skill_versions,
        )
        expected = (prompt_version, tool_catalog_version, provider_version, skill_versions)
        if actual != expected:
            raise CheckpointVersionError("Checkpoint runtime versions are incompatible")
        self._client.expire(self._key(run_id), self._ttl_seconds)
        return ContextEnvelopeV1.model_validate(checkpoint.context)


class RedisPublicEventStore:
    """Redis Stream implementation of the existing public event-store contract."""

    def __init__(
        self,
        client,
        *,
        ttl_seconds: int,
        max_events_per_run: int = 512,
        prefix: str = "agent:run",
    ):
        self._client = client
        self._ttl_seconds = ttl_seconds
        self.max_events_per_run = max_events_per_run
        self._prefix = prefix

    def _key(self, run_id: str) -> str:
        return f"{self._prefix}:{run_id}:events"

    def append(self, event: PublicAgentEvent) -> None:
        last = self._last_event(event.run_id)
        if last is not None and event.sequence <= last.sequence:
            raise ValueError("Public event sequence must be strictly increasing")
        key = self._key(event.run_id)
        pipe = self._client.pipeline(transaction=True)
        pipe.xadd(
            key,
            {"payload": json.dumps(public_agent_event_payload(event), ensure_ascii=False)},
            maxlen=self.max_events_per_run,
            approximate=True,
        )
        pipe.expire(key, self._ttl_seconds)
        pipe.execute()

    def replay(self, run_id: str, *, after_sequence: int = -1) -> list[PublicAgentEvent]:
        key = self._key(run_id)
        rows = self._client.xrange(key, min="-", max="+")
        events: list[PublicAgentEvent] = []
        for _stream_id, fields in rows:
            raw = fields.get("payload")
            if not raw:
                continue
            event = parse_public_agent_event_payload(json.loads(raw))
            if event.sequence > after_sequence:
                events.append(event)
        if rows:
            self._client.expire(key, self._ttl_seconds)
        return events

    def next_sequence(self, run_id: str) -> int:
        last = self._last_event(run_id)
        return last.sequence + 1 if last is not None else 0

    def _last_event(self, run_id: str) -> PublicAgentEvent | None:
        rows = self._client.xrevrange(self._key(run_id), max="+", min="-", count=1)
        if not rows:
            return None
        _stream_id, fields = rows[0]
        raw = fields.get("payload")
        return parse_public_agent_event_payload(json.loads(raw)) if raw else None


def build_redis_client(url: str):
    from redis import Redis

    return Redis.from_url(url, decode_responses=True, socket_connect_timeout=2, socket_timeout=2)
