import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI


ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_PATH)


def get_llm():
    """创建并返回大语言模型实例。"""

    api_key = os.getenv("LLM_API_KEY")
    model_name = os.getenv("LLM_MODEL")
    base_url = os.getenv("LLM_BASE_URL")

    if not api_key or not model_name:
        raise ValueError("请配置 LLM_API_KEY 和 LLM_MODEL")

    return ChatOpenAI(
    model=model_name,
    api_key=api_key,
    base_url=base_url,
    use_responses_api=False,
    timeout=30,
    max_retries=1,
    extra_body={
        "thinking": {"type": "disabled"}
    }
)
    