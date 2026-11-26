import httpx
import psycopg

from fastapi.testclient import TestClient
from openai import APITimeoutError, APIConnectionError
from langgraph.errors import GraphRecursionError
from langchain_core.exceptions import OutputParserException

from app.main import app
from app.api import diagnosis as diagnosis_api


client = TestClient(app)


def test_llm_timeout(monkeypatch):

    def fake_run_agent(question):
        raise APITimeoutError(
            httpx.Request("POST", "https://example.com")
        )

    monkeypatch.setattr(
        diagnosis_api, "run_agent", fake_run_agent
    )

    response = client.post(
        "/api/diagnose",
        json={"question": "订单服务CPU过高"}
    )

    assert response.status_code == 504
    assert response.json()["error_code"] == "LLM_TIMEOUT"


def test_llm_connection_error(monkeypatch):

    def fake_run_agent(question):
        raise APIConnectionError(
            request=httpx.Request("POST", "https://example.com")
        )

    monkeypatch.setattr(
        diagnosis_api, "run_agent", fake_run_agent
    )

    response = client.post(
        "/api/diagnose",
        json={"question": "订单服务CPU过高"}
    )

    assert response.status_code == 503
    assert response.json()["error_code"] == "LLM_UNAVAILABLE"


def test_graph_step_limit(monkeypatch):

    def fake_run_agent(question):
        raise GraphRecursionError("超过最大步数")

    monkeypatch.setattr(
        diagnosis_api, "run_agent", fake_run_agent
    )

    response = client.post(
        "/api/diagnose",
        json={"question": "订单服务CPU过高"}
    )

    assert response.status_code == 502
    assert response.json()["error_code"] == "AGENT_STEP_LIMIT"


def test_invalid_model_output(monkeypatch):

    def fake_run_agent(question):
        raise OutputParserException("输出格式错误")

    monkeypatch.setattr(
        diagnosis_api, "run_agent", fake_run_agent
    )

    response = client.post(
        "/api/diagnose",
        json={"question": "订单服务CPU过高"}
    )

    assert response.status_code == 502
    assert response.json()["error_code"] == "INVALID_MODEL_OUTPUT"


def test_database_unavailable(monkeypatch):

    def fake_list_records(limit):
        raise psycopg.OperationalError("数据库连接失败")

    monkeypatch.setattr(
        diagnosis_api,
        "list_diagnosis_records",
        fake_list_records
    )

    response = client.get("/api/diagnoses")

    assert response.status_code == 503
    assert response.json()["error_code"] == "DATABASE_UNAVAILABLE"