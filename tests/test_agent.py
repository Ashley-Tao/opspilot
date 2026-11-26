import pytest

from langchain_core.messages import HumanMessage, ToolMessage

from app.agent import nodes, verifier
from app.schemas.diagnosis import (
    DiagnosisReport,
    EvidenceItem,
    EvidenceClaim,
    PossibleCause
)


@pytest.mark.parametrize(
    "question, expected_service, expected_route",
    [
        ("为什么订单服务CPU过高？", "order-service", "retrieve"),
        ("PAYMENT-SERVICE 返回500", "payment-service", "retrieve"),
        ("数据库连接失败", "postgresql", "retrieve"),
        ("inventory-service 无法运行", None, "clarify"),
        ("CPU使用率过高", None, "clarify"),
        ("订单服务和支付服务都异常", None, "clarify"),
        ("支付服务返回500，是否与数据库连接异常有关？","payment-service","retrieve"),
        ("订单服务CPU过高，是否与payment-service异常有关？","order-service","retrieve"),
        ("订单服务和数据库都出现异常",None,"clarify"),
        ("inventory-service异常，是否与数据库有关？",None,"clarify")
     ]
)
def test_identify_service_and_route(
    question,
    expected_service,
    expected_route
):
    state = {"question": question}

    result = nodes.identify_service(state)
    state.update(result)

    assert state["service_name"] == expected_service
    assert nodes.route_service(state) == expected_route


def test_clarify_node():
    result = nodes.clarify_node({
        "service_name": None
    })

    assert "order-service" in result["messages"][0].content


def test_retrieve_node(monkeypatch):

    def fake_search_knowledge(query, k):
        assert query == "订单服务CPU过高"
        assert k == 3

        return [
            {
                "source": "cpu_high_usage.md",
                "content": "CPU使用率过高排查方法",
                "start_index": 0,
                "distance": 0.2
            }
        ]

    monkeypatch.setattr(
        nodes,
        "search_knowledge",
        fake_search_knowledge
    )

    result = nodes.retrieve_node({
        "question": "订单服务CPU过高"
    })

    assert len(result["knowledge"]) == 1
    assert result["knowledge"][0]["source"] == "cpu_high_usage.md"


def test_collect_evidence():
    state = {
        "messages": [
            HumanMessage(content="查询监控指标"),
            ToolMessage(
                content='{"service": "order-service", "cpu_percent": 96}',
                name="get_metrics",
                tool_call_id="call-1"
            ),
            ToolMessage(
                content='{"error": "Service not found"}',
                name="search_logs",
                tool_call_id="call-2"
            )
        ]
    }

    evidence = verifier.collect_evidence(state)

    assert len(evidence) == 1
    assert evidence[0].id == "E1"
    assert evidence[0].tool == "get_metrics"


def test_validate_references():
    evidence = [
        EvidenceItem(
            id="E1",
            tool="get_metrics",
            data={"cpu_percent": 96}
        )
    ]

    report = DiagnosisReport(
        confirmed_facts=[
            EvidenceClaim(
                statement="CPU使用率为96%",
                evidence_ids=["E1"]
            ),
            EvidenceClaim(
                statement="数据库连接异常",
                evidence_ids=["E999"]
            )
        ],
        possible_causes=[
            PossibleCause(
                description="请求量增长",
                evidence_ids=["E1", "E999"],
                verification_needed="检查请求量"
            )
        ],
        root_cause=EvidenceClaim(
            statement="数据库故障",
            evidence_ids=["E999"]
        ),
        missing_evidence=[],
        recommendations=[]
    )

    result = verifier.validate_references(report, evidence)

    assert len(result.confirmed_facts) == 1
    assert result.root_cause is None
    assert result.possible_causes[0].evidence_ids == ["E1"]


def test_verify_node_without_evidence(monkeypatch):

    def unexpected_llm():
        pytest.fail("没有证据时不应调用大模型")

    monkeypatch.setattr(
        verifier,
        "get_llm",
        unexpected_llm
    )

    result = verifier.verify_node({
        "messages": [
            HumanMessage(content="分析故障")
        ]
    })

    assert result["report"].root_cause is None
    assert result["report"].confirmed_facts == []
    assert result["evidence"] == []