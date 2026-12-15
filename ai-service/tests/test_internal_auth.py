import logging

from fastapi.testclient import TestClient

from app import main
from app.config import settings
from app.main import app
from app.observability import TraceIdFilter

client = TestClient(app)
BODY = {"query": "x"}


def test_api_rejects_missing_or_wrong_token(monkeypatch):
    monkeypatch.setattr(settings, "INTERNAL_API_TOKEN", "secret")
    assert client.post("/api/v1/search", json=BODY).status_code == 401
    wrong = client.post("/api/v1/search", json=BODY, headers={"X-Internal-Token": "nope"})
    assert wrong.status_code == 401


def test_right_token_passes_the_middleware(monkeypatch):
    monkeypatch.setattr(settings, "INTERNAL_API_TOKEN", "secret")
    response = client.get("/api/v1/metrics/latency", headers={"X-Internal-Token": "secret"})
    assert response.status_code == 200


def test_health_stays_public(monkeypatch):
    monkeypatch.setattr(settings, "INTERNAL_API_TOKEN", "secret")
    assert client.get("/health").status_code == 200


def test_the_callers_trace_id_is_in_the_log_lines(monkeypatch):
    seen = []

    class Collect(logging.Handler):
        def emit(self, record):
            seen.append(record.trace_id)

    handler = Collect()
    handler.addFilter(TraceIdFilter())
    log = logging.getLogger("test.trace")
    log.addHandler(handler)
    monkeypatch.setattr(main, "latency_snapshot", lambda: log.warning("x") or {})
    trace = "4bf92f3577b34da6a3ce929d0e0e4736"
    headers = {"X-Internal-Token": settings.INTERNAL_API_TOKEN or ""}

    client.get("/api/v1/metrics/latency", headers={**headers, "traceparent": f"00-{trace}-00f067aa0ba902b7-01"})
    client.get("/api/v1/metrics/latency", headers={**headers, "traceparent": "not a trace\tid"})

    assert seen == [trace, ""]
