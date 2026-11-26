import os
from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings


@lru_cache(maxsize=1)
def get_embeddings():
    """创建本地文本向量化模型。"""

    return HuggingFaceEmbeddings(
        model_name=os.getenv(
        "EMBEDDING_MODEL",
        "BAAI/bge-small-zh-v1.5"),
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
        query_encode_kwargs={
            "normalize_embeddings": True,
            "prompt": "为这个句子生成表示以用于检索相关文章："
        }
    )