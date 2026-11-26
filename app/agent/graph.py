from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import ToolNode, tools_condition
from app.agent.verifier import verify_node

from app.agent.llm import get_llm
from app.agent.prompts import SYSTEM_PROMPT
from app.agent.state import DiagnosisState
from app.agent.nodes import (
    identify_service,
    route_service,
    retrieve_node,
    clarify_node
)

from app.tools.metrics import get_metrics
from app.tools.logs import search_logs
from app.tools.service import get_service_status


TOOLS = [
    tool(get_metrics),
    tool(search_logs),
    tool(get_service_status)
]


def build_agent():
    """构建 OpsPilot 诊断工作流。"""

    llm = get_llm().bind_tools(TOOLS)

    def llm_node(state: DiagnosisState):
        """结合知识库和工具结果进行故障分析。"""

        knowledge_text = "\n\n".join(
            f"[{item['source']}:{item['start_index']}]\n"
            f"{item['content']}"
            for item in state["knowledge"]
        )

        system_prompt = f"""
{SYSTEM_PROMPT}

本次主要诊断服务：{state['service_name']}

以下是检索到的运维知识：
{knowledge_text}

知识库仅用于提供排查方法和历史经验。
当前故障的事实结论必须由工具数据支持。
优先查询目标服务，引用实际使用的知识文档名称。
"""

        messages = [
            SystemMessage(content=system_prompt)
        ] + state["messages"]

        response = llm.invoke(messages)

        return {"messages": [response]}

    builder = StateGraph(DiagnosisState)

    builder.add_node("identify_service", identify_service)
    builder.add_node("clarify", clarify_node)
    builder.add_node("retrieve", retrieve_node)
    builder.add_node("llm", llm_node)
    builder.add_node("tools", ToolNode(TOOLS))
    builder.add_node("verify", verify_node)

    builder.add_edge(START, "identify_service")

    builder.add_conditional_edges(
        "identify_service",
        route_service,
        {
            "clarify": "clarify",
            "retrieve": "retrieve"
        }
    )

    builder.add_edge("clarify", END)
    builder.add_edge("retrieve", "llm")

    builder.add_conditional_edges(
    "llm",
    tools_condition,
    {
        "tools": "tools",
        END: "verify"
    }
)

    builder.add_edge("verify", END)
    builder.add_edge("tools", "llm")

    return builder.compile()


def run_agent(question: str):
    agent = build_agent()

    return agent.invoke(
        {
            "messages": [HumanMessage(content=question)],
            "question": question,
            "service_name": None,
            "knowledge": [],
            "evidence": [],
            "report": None
        
        },
        config={"recursion_limit": 16}
    )