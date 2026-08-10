from app.core.agent_core.context import ContextBuilder
from app.core.agent_core.contracts import AgentRunRequest
from app.core.agent_core.redis_persistence import (
    RedisPublicEventStore,
    RedisRunCheckpointStore,
)
from app.schemas.agent_events import PublicRunStartedEvent


class FakePipeline:
    def __init__(self, redis):
        self.redis = redis
        self.operations = []

    def xadd(self, *args, **kwargs):
        self.operations.append(("xadd", args, kwargs))
        return self

    def expire(self, *args):
        self.operations.append(("expire", args, {}))
        return self

    def execute(self):
        for name, args, kwargs in self.operations:
            getattr(self.redis, name)(*args, **kwargs)


class FakeRedis:
    def __init__(self):
        self.values = {}
        self.streams = {}
        self.ttls = {}

    def set(self, key, value, ex):
        self.values[key] = value
        self.ttls[key] = ex

    def get(self, key):
        return self.values.get(key)

    def expire(self, key, seconds):
        self.ttls[key] = seconds

    def pipeline(self, transaction=True):
        assert transaction is True
        return FakePipeline(self)

    def xadd(self, key, fields, maxlen, approximate):
        assert approximate is True
        events = self.streams.setdefault(key, [])
        events.append((f"{len(events)}-0", fields))
        if len(events) > maxlen:
            del events[:-maxlen]

    def xrange(self, key, min, max):
        return list(self.streams.get(key, []))

    def xrevrange(self, key, max, min, count):
        return list(reversed(self.streams.get(key, [])))[:count]


def test_redis_checkpoint_store_restores_context_and_refreshes_ttl():
    client = FakeRedis()
    store = RedisRunCheckpointStore(client, ttl_seconds=1800)
    envelope = ContextBuilder().build(request=AgentRunRequest(question="Student visa documents", run_id="run-1"))

    store.save(envelope, prompt_version="v1", tool_catalog_version="1", provider_version="test")
    restored = store.load("run-1", prompt_version="v1", tool_catalog_version="1", provider_version="test")

    assert restored is not None
    assert restored.request.question == "Student visa documents"
    assert client.ttls["agent:run:run-1:context"] == 1800


def test_redis_stream_replays_only_events_after_client_cursor_and_refreshes_ttl():
    client = FakeRedis()
    store = RedisPublicEventStore(client, ttl_seconds=1800)
    first = PublicRunStartedEvent(run_id="run-1", sequence=0, timestamp="2026-08-09T12:00:00Z")
    second = PublicRunStartedEvent(run_id="run-1", sequence=1, timestamp="2026-08-09T12:00:01Z")

    store.append(first)
    store.append(second)

    assert store.next_sequence("run-1") == 2
    assert [event.sequence for event in store.replay("run-1", after_sequence=0)] == [1]
    assert client.ttls["agent:run:run-1:events"] == 1800
