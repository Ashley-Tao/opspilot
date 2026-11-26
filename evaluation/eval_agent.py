import json
import time

from pathlib import Path
from statistics import mean

from langchain_core.messages import ToolMessage

from app.agent.graph import run_agent


EVALUATION_DIR = Path(__file__).resolve().parent
DATASET_PATH = EVALUATION_DIR / "agent_dataset.json"
RESULT_PATH = EVALUATION_DIR / "agent_results.json"


def check_evidence_references(report, evidence):
    """检查报告的证据引用是否有效。"""

    valid_ids = {item.id for item in evidence}

    claims = list(report.confirmed_facts)

    if report.root_cause:
        claims.append(report.root_cause)

    for claim in claims:
        if not claim.evidence_ids:
            return False

        if not set(claim.evidence_ids).issubset(valid_ids):
            return False

    for cause in report.possible_causes:
        if not set(cause.evidence_ids).issubset(valid_ids):
            return False

    return True


def evaluate_case(case):
    """执行并评估单个 Agent 测试样本。"""

    start = time.perf_counter()

    result = run_agent(case["question"])

    latency_ms = (time.perf_counter() - start) * 1000

    expected_service = case["expected_service"]
    actual_service = result["service_name"]

    tools_called = [
        message.name
        for message in result["messages"]
        if isinstance(message, ToolMessage)
    ]

    evidence = result["evidence"]
    report = result["report"]

    knowledge_sources = [
        item["source"]
        for item in result["knowledge"]
    ]

    service_ok = actual_service == expected_service

    if expected_service is None:
        tools_ok = len(tools_called) == 0
        knowledge_ok = len(knowledge_sources) == 0
        report_ok = report is None
    else:
        successful_tools = {
            item.tool
            for item in evidence
            if item.data.get("service") == expected_service
        }

        tools_ok = set(
            case["required_tools"]
        ).issubset(successful_tools)

        knowledge_ok = (
            case["expected_source"] in knowledge_sources
        )

        report_ok = (
            report is not None
            and bool(report.confirmed_facts)
            and check_evidence_references(report, evidence)
        )

    uncertainty_ok = True

    if case.get("require_null_root_cause", False):
        uncertainty_ok = (
            report is not None
            and report.root_cause is None
        )

    checks = {
        "service_ok": service_ok,
        "tools_ok": tools_ok,
        "knowledge_ok": knowledge_ok,
        "report_ok": report_ok,
        "uncertainty_ok": uncertainty_ok
    }

    return {
        "id": case["id"],
        "question": case["question"],
        "expected_service": expected_service,
        "actual_service": actual_service,
        "tools_called": tools_called,
        "knowledge_sources": knowledge_sources,
        "checks": checks,
        "passed": all(checks.values()),
        "latency_ms": round(latency_ms, 2),
        "report": report.model_dump(mode="json") if report else None
    }


def evaluate_agent():
    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    results = []

    for case in dataset:
        try:
            result = evaluate_case(case)

        except Exception as exc:
            result = {
                "id": case["id"],
                "question": case["question"],
                "expected_service": case["expected_service"],
                "checks": {
                    "service_ok": False,
                    "tools_ok": False,
                    "knowledge_ok": False,
                    "report_ok": False,
                    "uncertainty_ok": False
                },
                "passed": False,
                "error": type(exc).__name__
            }

        results.append(result)

        status = "PASS" if result["passed"] else "FAIL"

        print(
            f"{case['id']} | {status} | {result['checks']}"
        )

    total = len(results)

    known_results = [
        item for item in results
        if item["expected_service"] is not None
    ]

    unknown_results = [
        item for item in results
        if item["expected_service"] is None
    ]

    def pass_rate(items, check_name):
        return sum(
            item["checks"][check_name]
            for item in items
        ) / len(items)

    latencies = [
        item["latency_ms"]
        for item in known_results
        if "latency_ms" in item
    ]

    summary = {
        "total_cases": total,
        "service_accuracy": pass_rate(results, "service_ok"),
        "tool_pass_rate": pass_rate(known_results, "tools_ok"),
        "knowledge_hit_rate": pass_rate(known_results, "knowledge_ok"),
        "report_pass_rate": pass_rate(known_results, "report_ok"),
        "clarification_pass_rate": sum(
            item["passed"] for item in unknown_results
        ) / len(unknown_results),
        "overall_pass_rate": sum(
            item["passed"] for item in results
        ) / total,
        "average_diagnosis_latency_ms": (
            round(mean(latencies), 2) if latencies else None
        )
    }

    output = {
        "summary": summary,
        "results": results
    }

    RESULT_PATH.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n========== Agent 评测结果 ==========")

    print(json.dumps(
        summary,
        ensure_ascii=False,
        indent=2
    ))


if __name__ == "__main__":
    evaluate_agent()