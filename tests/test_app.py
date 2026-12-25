import json
import logging

import pytest

from app.converter import ConversionError, convert
from app.logging_setup import JsonFormatter
from app.main import create_app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("DEMO_ENDPOINTS", "true")
    monkeypatch.setenv("STUDENT_ID", "20262022005")
    return create_app().test_client()


@pytest.mark.parametrize(
    "value, source, target, expected",
    [(1, "km", "m", 1000), (1, "mi", "km", 1.609344), (1, "lb", "g", 453.59237),
     (100, "c", "f", 212), (0, "K", "C", -273.15)],
)
def test_convert(value, source, target, expected):
    assert convert(value, source, target) == pytest.approx(expected)


@pytest.mark.parametrize("args", [(1, "km", "kg"), (1, "abc", "m"), (-300, "c", "k")])
def test_convert_rejects_impossible_requests(args):
    with pytest.raises(ConversionError):
        convert(*args)


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "ok"


def test_index_shows_student_id(client):
    assert client.get("/").get_json()["student_id"] == "20262022005"


def test_convert_endpoint(client):
    response = client.get("/convert?value=10&from=km&to=m")
    assert response.status_code == 200
    assert response.get_json()["result"] == 10000


@pytest.mark.parametrize("query", ["value=ten&from=km&to=m", "value=nan&from=km&to=m",
                                   "value=1&from=km&to=kg", ""])
def test_convert_endpoint_rejects_bad_input(client, query):
    assert client.get(f"/convert?{query}").status_code == 400


def test_unknown_page_is_404(client):
    assert client.get("/nothing-here").status_code == 404


def test_unexpected_error_returns_500_without_details(client):
    response = client.get("/demo/error")
    assert response.status_code == 500
    assert response.get_json() == {"error": "internal server error"}


def test_metrics_count_requests(client):
    client.get("/units")
    body = client.get("/metrics").get_data(as_text=True)
    assert 'http_requests_total{endpoint="/units",method="GET",status="200"}' in body
    assert "http_request_duration_seconds_bucket" in body


def test_logs_are_json():
    record = logging.LogRecord("x", logging.WARNING, __file__, 1, "hello", None, None)
    entry = json.loads(JsonFormatter().format(record))
    assert entry["level"] == "warning"
    assert entry["message"] == "hello"
