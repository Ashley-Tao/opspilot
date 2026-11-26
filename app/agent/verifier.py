import json

from langchain_core.messages import (
    AIMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage
)

from app.agent.llm import get_llm
from app.agent.state import DiagnosisState
from app.schemas.diagnosis import DiagnosisReport, EvidenceItem


VERIFIER_PROMPT = """
你是 OpsPilot 的故障诊断验证助手。

你的任务是根据实际工具证据审核初步诊断报告。

要求：
1. 已确认事实必须得到工具证据的直接支持。
2. 每条已确认事实必须引用真实存在的证据编号。
3. 相关性不能直接证明因果关系。
4. 无法确认根因时，root_cause 必须为 null。
5. 缺少证据的分析只能列为可能原因。
6. 历史案例和知识库只能提供排查参考。
7. 明确说明每个可能原因还需要哪些证据。
8. 使用中文生成符合指定数据结构的报告。
"""


def collect_evidence(state: DiagnosisState):
    """从工具消息中提取成功的查询结果。"""

    evidence = []

    for message in state["messages"]:
        if not isinstance(message, ToolMessage):
            continue

        if message.status == "error":
            continue

        try:
            data = json.loads(str(message.text))
        except json.JSONDecodeError:
            continue

        if not isinstance(data, dict) or "error" in data:
            continue

        evidence.append(
            EvidenceItem(
                id=f"E{len(evidence) + 1}",
                tool=message.name or "unknown",
                data=data
            )
        )

    return evidence


def validate_references(report, evidence):
    """检查报告引用的证据编号。"""

    valid_ids = {item.id for item in evidence}
    valid_facts = []

    for fact in report.confirmed_facts:
        if set(fact.evidence_ids).issubset(valid_ids):
            valid_facts.append(fact)
        else:
            report.missing_evidence.append(
                f"缺少有效证据：{fact.statement}"
            )

    report.confirmed_facts = valid_facts

    if report.root_cause:
        if not set(report.root_cause.evidence_ids).issubset(valid_ids):
            report.root_cause = None

    for cause in report.possible_causes:
        cause.evidence_ids = [
            item_id for item_id in cause.evidence_ids
            if item_id in valid_ids
        ]

    return report


def verify_node(state: DiagnosisState):
    """验证初步诊断并生成结构化报告。"""

    evidence = collect_evidence(state)

    if not evidence:
        report = DiagnosisReport(
            confirmed_facts=[],
            possible_causes=[],
            missing_evidence=["没有获得可用的工具数据"],
            recommendations=["重新查询监控指标和日志"]
        )
    else:
        verifier = get_llm().with_structured_output(
            DiagnosisReport,
            method="function_calling"
        )

        evidence_text = json.dumps(
            [item.model_dump() for item in evidence],
            ensure_ascii=False
        )

        knowledge_text = json.dumps(
            state["knowledge"],
            ensure_ascii=False
        )

        request = f"""
用户问题：
{state['question']}

实际工具证据：
{evidence_text}

检索到的知识：
{knowledge_text}

初步诊断：
{state['messages'][-1].text}
"""

        report = verifier.invoke([
            SystemMessage(content=VERIFIER_PROMPT),
            HumanMessage(content=request)
        ])

        report = validate_references(report, evidence)

    if report.root_cause:
        answer = f"已确认根因：{report.root_cause.statement}"
    else:
        answer = "诊断完成，当前证据尚不足以确认最终根因。"

    return {
        "evidence": evidence,
        "report": report,
        "messages": [AIMessage(content=answer)]
    }