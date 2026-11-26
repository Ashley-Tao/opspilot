from pathlib import Path
from functools import lru_cache

from langchain_chroma import Chroma

from app.rag.embeddings import get_embeddings


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHROMA_DIR = PROJECT_ROOT / "data" / "chroma_db"


@lru_cache(maxsize=1)
def get_vector_store():
    """获取本地 Chroma 向量数据库实例。"""

    return Chroma(
        collection_name="opspilot_knowledge",
        embedding_function=get_embeddings(),
        persist_directory=str(CHROMA_DIR),
        collection_configuration={
            "hnsw": {
                "space": "cosine"
            }
        }
    )