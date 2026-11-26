from app.rag.vector_store import get_vector_store


def search_knowledge(query: str, k: int = 3) -> list[dict]:
    """根据用户问题检索相关运维知识。"""

    query = query.strip()

    if not query:
        raise ValueError("检索问题不能为空")

    if k < 1:
        raise ValueError("k 必须大于 0")

    vector_store = get_vector_store()

    results = vector_store.similarity_search_with_score(
        query=query,
        k=k
    )

    knowledge = []

    for document, distance in results:
        knowledge.append({
            "source": document.metadata["source"],
            "start_index": document.metadata["start_index"],
            "content": document.page_content,
            "distance": round(float(distance), 4)
        })

    return knowledge