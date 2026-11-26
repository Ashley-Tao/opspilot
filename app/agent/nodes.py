import re

from langchain_core.messages import AIMessage

from app.agent.state import DiagnosisState
from app.rag.retrieval import search_knowledge


SERVICE_ALIASES = {
    "order-service": ["订单服务", "订单"],
    "payment-service": ["支付服务", "支付"],
    "postgresql": ["数据库服务", "数据库", "postgres"]
}


def find_service_candidates(question: str) -> set[str]:
    """提取问题中提及的服务。"""

    candidates = set(
        re.findall(r"[a-z][a-z0-9-]*-service", question)
    )

    if "postgresql" in question:
        candidates.add("postgresql")

    if not candidates:
        for service_name, aliases in SERVICE_ALIASES.items():
            if any(alias in question for alias in aliases):
                candidates.add(service_name)

    return candidates


def identify_service(state: DiagnosisState):
    """识别主要故障服务。"""

    question = state["question"].lower()

    primary_question = re.split(
        r"是否与|是否由|是否因为|是不是因为|可能与",
        question,
        maxsplit=1
    )[0]

    candidates = find_service_candidates(primary_question)

    if not candidates:
        candidates = find_service_candidates(question)

    if len(candidates) == 1:
        service_name = next(iter(candidates))

        if service_name in SERVICE_ALIASES:
            return {"service_name": service_name}

    return {"service_name": None}

def route_service(state: DiagnosisState):
    """根据服务识别结果决定下一步。"""

    if state["service_name"] is None:
        return "clarify"

    return "retrieve"


def clarify_node(state: DiagnosisState):
    """提示用户提供有效的服务名称。"""

    return {
        "messages": [
            AIMessage(
                content=(
                    "无法确定需要诊断的服务。"
                    "请指定以下一个服务："
                    "order-service、payment-service 或 postgresql。"
                )
            )
        ]
    }


def retrieve_node(state: DiagnosisState):
    """检索相关运维知识。"""

    knowledge = search_knowledge(
        query=state["question"],
        k=3
    )

    return {"knowledge": knowledge}