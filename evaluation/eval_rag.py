import json
import time

from pathlib import Path
from statistics import mean

from app.rag.retrieval import search_knowledge


EVALUATION_DIR = Path(__file__).resolve().parent
DATASET_PATH = EVALUATION_DIR / "rag_dataset.json"
RESULT_PATH = EVALUATION_DIR / "rag_results.json"


def evaluate_rag():
    dataset = json.loads(
        DATASET_PATH.read_text(encoding="utf-8")
    )

    results = []

    # 预热模型，把首次模型加载时间排除在检索耗时之外
    search_knowledge("运维故障排查", k=1)

    for case in dataset:
        start = time.perf_counter()

        documents = search_knowledge(
            case["question"],
            k=3
        )

        latency_ms = (
            time.perf_counter() - start
        ) * 1000

        sources = [
            document["source"]
            for document in documents
        ]

        expected = case["expected_source"]

        hit_at_1 = bool(sources) and sources[0] == expected
        hit_at_3 = expected in sources

        result = {
            "id": case["id"],
            "question": case["question"],
            "expected_source": expected,
            "retrieved_sources": sources,
            "hit_at_1": hit_at_1,
            "hit_at_3": hit_at_3,
            "latency_ms": round(latency_ms, 2)
        }

        results.append(result)

        status = "PASS" if hit_at_3 else "FAIL"

        print(
            f"{case['id']} | {status} | "
            f"{latency_ms:.2f}ms | {sources}"
        )

    total = len(results)

    summary = {
        "total_cases": total,
        "hit_at_1": sum(
            item["hit_at_1"] for item in results
        ) / total,
        "hit_at_3": sum(
            item["hit_at_3"] for item in results
        ) / total,
        "average_latency_ms": round(
            mean(item["latency_ms"] for item in results),
            2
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

    print("\n========== RAG 评测结果 ==========")
    print(f"测试数量: {total}")
    print(f"Hit@1: {summary['hit_at_1']:.2%}")
    print(f"Hit@3: {summary['hit_at_3']:.2%}")
    print(f"平均检索耗时: {summary['average_latency_ms']} ms")


if __name__ == "__main__":
    evaluate_rag()