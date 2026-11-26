import psycopg

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from openai import (
    APIError,
    APITimeoutError,
    APIConnectionError,
    RateLimitError
)

from langgraph.errors import GraphRecursionError
from langchain_core.exceptions import OutputParserException


def error_response(status_code: int, error_code: str, detail: str):
    """构建统一的异常响应。"""

    return JSONResponse(
        status_code=status_code,
        content={
            "error_code": error_code,
            "detail": detail
        }
    )


def register_exception_handlers(app: FastAPI):

    @app.exception_handler(APIError)
    async def handle_llm_error(request: Request, exc: APIError):

        if isinstance(exc, APITimeoutError):
            return error_response(
                504,
                "LLM_TIMEOUT",
                "模型请求超时，请稍后重试"
            )

        if isinstance(exc, RateLimitError):
            return error_response(
                503,
                "LLM_RATE_LIMITED",
                "模型服务繁忙，请稍后重试"
            )

        if isinstance(exc, APIConnectionError):
            return error_response(
                503,
                "LLM_UNAVAILABLE",
                "暂时无法连接模型服务"
            )

        return error_response(
            502,
            "LLM_UPSTREAM_ERROR",
            "模型服务调用失败"
        )

    @app.exception_handler(GraphRecursionError)
    async def handle_graph_error(request, exc):

        return error_response(
            502,
            "AGENT_STEP_LIMIT",
            "Agent 超过最大执行步数"
        )

    @app.exception_handler(OutputParserException)
    async def handle_output_error(request, exc):

        return error_response(
            502,
            "INVALID_MODEL_OUTPUT",
            "模型生成的诊断报告格式无效"
        )

    @app.exception_handler(psycopg.Error)
    async def handle_database_error(request, exc):

        if isinstance(exc, psycopg.OperationalError):
            return error_response(
                503,
                "DATABASE_UNAVAILABLE",
                "数据库暂时不可用"
            )

        return error_response(
            500,
            "DATABASE_ERROR",
            "数据库操作失败"
        )