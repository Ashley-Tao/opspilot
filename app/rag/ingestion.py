from pathlib import Path

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.rag.vector_store import get_vector_store


PROJECT_ROOT = Path(__file__).resolve().parents[2]
KNOWLEDGE_DIR = PROJECT_ROOT / "data" / "knowledge"


def load_documents():
    """读取知识库中的 Markdown 文档。"""

    documents = []

    for file_path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        content = file_path.read_text(encoding="utf-8")

        if content.strip():
            document = Document(
                page_content=content,
                metadata={"source": file_path.name}
            )

            documents.append(document)

    return documents


def split_documents(documents):
    """将文档切分为较小的文本片段。"""

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=200,
        chunk_overlap=40,
        add_start_index=True,
        separators=["\n\n", "\n", "。", "；", "，", ""]
    )

    return splitter.split_documents(documents)


def build_knowledge_base():
    """构建 OpsPilot 向量知识库。"""

    documents = load_documents()

    if not documents:
        raise ValueError("知识库中没有可用文档")

    chunks = split_documents(documents)

    print(f"原始文档数量: {len(documents)}")
    print(f"切分后 Chunk 数量: {len(chunks)}")

    vector_store = get_vector_store()

    ids = [
        f"{chunk.metadata['source']}:{chunk.metadata['start_index']}"
        for chunk in chunks
    ]

    existing_ids = set(vector_store.get(include=[])["ids"])

    vector_store.add_documents(
        documents=chunks,
        ids=ids
    )

    # 清理文档更新后已过期的向量记录
    stale_ids = existing_ids - set(ids)

    if stale_ids:
        vector_store.delete(ids=list(stale_ids))

    print("知识库构建成功")
    print(f"入库记录数量: {len(vector_store.get(include=[])['ids'])}")


if __name__ == "__main__":
    build_knowledge_base()