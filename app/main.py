import logging
from time import perf_counter
from uuid import uuid4

from fastapi import FastAPI, Request

from app.api.diagnosis import router as diagnosis_router
from app.core.error import (
    register_exception_handlers,
    error_response
)
from app.core.logging_config import configure_logging


logger = configure_logging()

app = FastAPI(title="OpsPilot")

register_exception_handlers(app)

app.include_router(diagnosis_router, prefix="/api")


@app.middleware("http")
async def log_requests(request: Request, call_next):

    request_id = uuid4().hex
    start = perf_counter()

    request.state.request_id = request_id

    try:
        response = await call_next(request)

    except Exception as exc:
        logger.error(
            "request_failed request_id=%s error_type=%s",
            request_id,
            type(exc).__name__
        )

        response = error_response(
            500,
            "INTERNAL_ERROR",
            "系统处理请求失败"
        )

    duration_ms = (perf_counter() - start) * 1000

    response.headers["X-Request-ID"] = request_id

    response.headers["X-Process-Time-Ms"] = (
        f"{duration_ms:.2f}"
    )

    level = logging.INFO

    if response.status_code >= 500:
        level = logging.ERROR
    elif response.status_code >= 400:
        level = logging.WARNING

    logger.log(
        level,
        "request_id=%s method=%s path=%s status=%s duration_ms=%.2f",
        request_id,
        request.method,
        request.url.path,
        response.status_code,
        duration_ms
    )

    return response


@app.get("/")
def root():
    return {"message": "Welcome to OpsPilot"}


@app.get("/health")
def health_check():
    return {"status": "ok"}