from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage, ToolMessage

from app.main import app
from app.api import diagnosis as diagnosis_api
from app.schemas.diagnosis import (
    DiagnosisResponse,
    DiagnosisReport,
    DiagnosisHistoryItem,
    EvidenceClaim,
    EvidenceItem
)


client = TestClient(app)

TEST_TIME = datetime(2026, 11, 26, tzinfo=timezone.utc)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize("question", ["", "   "])
def test_empty_question(question):
    response = client.post(
        "/api/diagnose",
        json={"question": question}
    )

    assert response.status_code == 422


def test_diagnosis_success(monkeypatch):

    def fake_run_agent(question):
        return {
            "messages": [
                ToolMessage(
                    content='{"cpu_percent": 96}',
                    name="get_metrics",
                    tool_call_id="call-1"
                ),
                AIMessage(content="诊断完成")
            ],
            "service_name": "order-service",
            "knowledge": [
                {"source": "cpu_high_usage.md"}
            ],
            "evidence": [
                EvidenceItem(
                    id="E1",
                    tool="get_metrics",
                    data={"cpu_percent": 96}
                )
            ],
            "report": DiagnosisReport(
                confirmed_facts=[
                    EvidenceClaim(
                        statement="CPU使用率为96%",
                        evidence_ids=["E1"]
                    )
                ],
                possible_causes=[],
                missing_evidence=[],
                recommendations=[]
            )
        }

    def fake_save_diagnosis(response):
        assert response.service_name == "order-service"
        assert response.report is not None

        return 101, TEST_TIME

    monkeypatch.setattr(
        diagnosis_api, "run_agent", fake_run_agent
    )

    monkeypatch.setattr(
        diagnosis_api, "save_diagnosis", fake_save_diagnosis
    )

    response = client.post(
        "/api/diagnose",
        json={"question": "订单服务CPU使用率过高"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == 101
    assert data["service_name"] == "order-service"
    assert data["tools_called"] == ["get_metrics"]
    assert data["knowledge_sources"] == ["cpu_high_usage.md"]
    assert data["report"] is not None


def test_unknown_service(monkeypatch):

    def fake_run_agent(question):
        return {
            "messages": [
                AIMessage(content="无法确定需要诊断的服务")
            ],
            "service_name": None,
            "knowledge": [],
            "evidence": [],
            "report": None
        }

    def unexpected_save(response):
        pytest.fail("未知服务不应该保存诊断记录")

    monkeypatch.setattr(
        diagnosis_api, "run_agent", fake_run_agent
    )

    monkeypatch.setattr(
        diagnosis_api, "save_diagnosis", unexpected_save
    )

    response = client.post(
        "/api/diagnose",
        json={"question": "inventory-service 异常"}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] is None
    assert data["report"] is None
    assert data["tools_called"] == []


def test_list_diagnoses(monkeypatch):

    def fake_list_records(limit):
        assert limit == 20

        return [
            DiagnosisHistoryItem(
                id=101,
                question="CPU使用率过高",
                service_name="order-service",
                created_at=TEST_TIME
            )
        ]

    monkeypatch.setattr(
        diagnosis_api,
        "list_diagnosis_records",
        fake_list_records
    )

    response = client.get("/api/diagnoses")

    assert response.status_code == 200
    assert response.json()[0]["id"] == 101


def test_get_diagnosis(monkeypatch):

    def fake_get_record(record_id):
        assert record_id == 101

        return DiagnosisResponse(
            id=101,
            question="CPU使用率过高",
            answer="诊断完成",
            tools_called=["get_metrics"],
            service_name="order-service",
            created_at=TEST_TIME
        )

    monkeypatch.setattr(
        diagnosis_api,
        "get_diagnosis_record",
        fake_get_record
    )

    response = client.get("/api/diagnoses/101")

    assert response.status_code == 200
    assert response.json()["id"] == 101


def test_record_not_found(monkeypatch):

    monkeypatch.setattr(
        diagnosis_api,
        "get_diagnosis_record",
        lambda record_id: None
    )

    response = client.get("/api/diagnoses/999999")

    assert response.status_code == 404


@pytest.mark.parametrize("limit", [0, 101])
def test_invalid_limit(limit):
    response = client.get(
        "/api/diagnoses",
        params={"limit": limit}
    )

    assert response.status_code == 422