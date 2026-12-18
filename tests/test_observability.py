import asyncio
import json
import logging
from dataclasses import replace
from datetime import datetime

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from app.observability import Metrics, install, level_for, metrics, percentile
from app.storage import storage

client = TestClient(app)

REQUIRED_FIELDS = {"ts", "level", "event", "request_id", "method", "path", "status", "duration_ms"}


@pytest.fixture(autouse=True)
def fresh_state():
    metrics.reset()
    storage.clear()


def log_rows(capsys) -> list[dict]:
    lines = capsys.readouterr().out.splitlines()
    return [json.loads(line) for line in lines if line.startswith("{")]


def request_rows(capsys) -> list[dict]:
    return [row for row in log_rows(capsys) if row["event"] == "request"]


def test_request_is_one_json_line_with_required_fields(capsys):
    client.get("/health")

    rows = request_rows(capsys)

    assert len(rows) == 1
    assert REQUIRED_FIELDS <= set(rows[0])
    assert rows[0]["method"] == "GET"
    assert rows[0]["path"] == "/health"
    assert rows[0]["status"] == 200
    assert rows[0]["duration_ms"] >= 0


def test_timestamp_is_iso_with_timezone(capsys):
    client.get("/health")

    stamp = datetime.fromisoformat(request_rows(capsys)[0]["ts"])

    assert stamp.tzinfo is not None
    assert stamp.utcoffset().total_seconds() == 0


def test_level_depends_on_status(capsys):
    client.get("/health")
    client.get("/items/987654")
    client.post("/items", json={"title": ""})

    levels = {row["status"]: row["level"] for row in request_rows(capsys)}

    assert levels == {200: "info", 404: "warning", 422: "warning"}


def test_level_for_boundaries():
    assert level_for(399) == logging.INFO
    assert level_for(400) == logging.WARNING
    assert level_for(499) == logging.WARNING
    assert level_for(500) == logging.ERROR


def test_request_id_differs_per_request_and_matches_header(capsys):
    first = client.get("/health")
    second = client.get("/health")

    rows = request_rows(capsys)

    assert first.headers["X-Request-ID"] == rows[0]["request_id"]
    assert second.headers["X-Request-ID"] == rows[1]["request_id"]
    assert rows[0]["request_id"] != rows[1]["request_id"]


def test_item_created_event_is_logged(capsys):
    created = client.post("/items", json={"title": "Знайдений ключ"}).json()

    events = [row for row in log_rows(capsys) if row["event"] == "item.created"]

    assert [row["item_id"] for row in events] == [created["id"]]


def test_service_start_event_is_logged(capsys):
    local = replace(settings, app_env="local")

    async def start() -> None:
        async with local.lifespan(app):
            pass

    asyncio.run(start())

    events = [row for row in log_rows(capsys) if row["event"] == "service.start"]

    assert len(events) == 1
    assert events[0]["env"] == "local"


def test_unhandled_exception_is_logged_as_500_and_raised_again(capsys):
    broken = FastAPI()
    install(broken)

    @broken.get("/boom")
    def boom():
        raise ValueError("зламано навмисно")

    with pytest.raises(ValueError):
        TestClient(broken).get("/boom")

    rows = request_rows(capsys)

    assert len(rows) == 1
    assert rows[0]["status"] == 500
    assert rows[0]["level"] == "error"
    assert rows[0]["error"] == "ValueError"
    assert metrics.snapshot()["errors_total"] == 1


def test_client_sees_500_when_endpoint_fails():
    broken = FastAPI()
    install(broken)

    @broken.get("/boom")
    def boom():
        raise ValueError("зламано навмисно")

    response = TestClient(broken, raise_server_exceptions=False).get("/boom")

    assert response.status_code == 500


def test_metrics_count_every_request_by_code():
    client.get("/health")
    client.get("/items")
    client.get("/items/987654")
    client.post("/items", json={"title": ""})

    snapshot = client.get("/metrics").json()

    assert snapshot["requests_total"] == 4
    assert snapshot["status_codes"] == {"200": 2, "404": 1, "422": 1}


def test_errors_total_ignores_client_errors():
    client.get("/items/987654")
    client.post("/items", json={"title": ""})

    assert client.get("/metrics").json()["errors_total"] == 0


def test_metrics_has_p95_of_durations():
    client.get("/health")

    assert client.get("/metrics").json()["duration_ms_p95"] >= 0


def test_percentile_picks_value_below_which_95_percent_fall():
    values = [float(n) for n in range(1, 101)]

    assert percentile(values, 0.95) == 95.0
    assert percentile([], 0.95) == 0.0


def test_p95_shows_the_tail_that_mean_hides():
    sample = Metrics()
    for _ in range(90):
        sample.record(200, 10.0)
    for _ in range(10):
        sample.record(200, 2000.0)

    assert sample.snapshot()["duration_ms_p95"] == 2000.0


def test_metrics_remember_only_recent_durations():
    sample = Metrics(sample_size=3)
    for duration in (1.0, 2.0, 3.0, 400.0, 500.0, 600.0):
        sample.record(200, duration)

    snapshot = sample.snapshot()

    assert snapshot["requests_total"] == 6
    assert snapshot["duration_ms_p95"] == 600.0
