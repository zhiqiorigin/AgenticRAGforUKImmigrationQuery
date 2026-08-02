from __future__ import annotations

from collections import Counter
from threading import Lock
from time import perf_counter
import os

from fastapi import FastAPI, Request, Response


class RuntimeMetrics:
    def __init__(self) -> None:
        self._lock = Lock()
        self.requests = Counter()
        self.agent_runs = Counter()
        self.request_duration_ms: list[float] = []

    def record_request(self, method: str, path: str, status: int, duration_ms: float) -> None:
        route = path.replace('"', '_')[:120]
        with self._lock:
            self.requests[(method, route, str(status))] += 1
            self.request_duration_ms.append(duration_ms)
            self.request_duration_ms = self.request_duration_ms[-1000:]

    def record_agent(self, status: str) -> None:
        with self._lock:
            self.agent_runs[status] += 1

    def render(self) -> str:
        with self._lock:
            lines = ["# TYPE ukvc_python_http_requests_total counter"]
            for (method, route, status), count in self.requests.items():
                lines.append(f'ukvc_python_http_requests_total{{method="{method}",route="{route}",status="{status}"}} {count}')
            lines.append("# TYPE ukvc_python_agent_runs_total counter")
            for status, count in self.agent_runs.items():
                lines.append(f'ukvc_python_agent_runs_total{{status="{status}"}} {count}')
            return "\n".join(lines) + "\n"


runtime_metrics = RuntimeMetrics()


def configure_observability(app: FastAPI) -> None:
    @app.middleware("http")
    async def measure_request(request: Request, call_next):
        started = perf_counter()
        response = await call_next(request)
        runtime_metrics.record_request(
            request.method, request.url.path, response.status_code,
            (perf_counter() - started) * 1000,
        )
        return response

    @app.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        return Response(runtime_metrics.render(), media_type="text/plain; version=0.0.4")

    try:
        from opentelemetry import metrics, trace
        from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
        from opentelemetry.sdk.metrics import MeterProvider
        from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
        from opentelemetry.sdk.resources import Resource
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor

        endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").rstrip("/")
        if endpoint and os.getenv("OTEL_SDK_DISABLED", "false").lower() != "true":
            resource = Resource.create({"service.name": os.getenv("OTEL_SERVICE_NAME", "ukvisacompass-python")})
            tracer_provider = TracerProvider(resource=resource)
            tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=f"{endpoint}/v1/traces")))
            trace.set_tracer_provider(tracer_provider)
            metric_reader = PeriodicExportingMetricReader(OTLPMetricExporter(endpoint=f"{endpoint}/v1/metrics"))
            metrics.set_meter_provider(MeterProvider(resource=resource, metric_readers=[metric_reader]))
        FastAPIInstrumentor.instrument_app(app)
    except ImportError:
        # OTLP is optional in local tests; Prometheus metrics and business ledger remain active.
        pass
