from datetime import datetime, timezone
from functools import wraps
from time import perf_counter

from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

exporter = InMemorySpanExporter(max_spans=128)
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(exporter))
tracer = provider.get_tracer("atlas")
reader = InMemoryMetricReader()
meter = MeterProvider(metric_readers=[reader]).get_meter("atlas")
latency = meter.create_histogram("policy.latency", unit="ms")
lag = meter.create_histogram("ingest.lag", unit="s")
rate = meter.create_histogram("quarantine.rate", unit="1")
divergence = meter.create_histogram("projection.pending", unit="1")


def traced(name):
    def wrap(fn):
        @wraps(fn)
        def inner(*args, **kwargs):
            with tracer.start_as_current_span(
                name, record_exception=False, set_status_on_exception=False
            ):
                start = perf_counter()
                result = fn(*args, **kwargs)
                if name == "policy":
                    latency.record(1000 * (perf_counter() - start))
                return result

        return inner

    return wrap


def observe(e):
    lag.record(max(0, (datetime.now(timezone.utc) - e.observed).total_seconds()))
