from fastapi.testclient import TestClient

from app.main import app
from app.api import diagnosis as diagnosis_api


client = TestClient(app)


def test_request_headers():
    response = client.get("/health")

    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert "X-Process-Time-Ms" in response.headers

    assert float(
        response.headers["X-Process-Time-Ms"]
    ) >= 0


def test_unexpected_error(monkeypatch):

    def fake_run_agent(question):
        raise RuntimeError("模拟系统内部异常")

    monkeypatch.setattr(
        diagnosis_api,
        "run_agent",
        fake_run_agent
    )

    response = client.post(
        "/api/diagnose",
        json={"question": "订单服务CPU过高"}
    )

    assert response.status_code == 500
    assert response.json()["error_code"] == "INTERNAL_ERROR"
    assert "X-Request-ID" in response.headers