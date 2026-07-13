from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import ORJSONResponse

from app.api.routes import router
from app.config import get_settings
from app.exceptions import (
    AIResponseValidationError,
    ExternalProcessError,
    OpenAIAnalysisError,
    VideoEngineError,
    VideoValidationError,
)
from app.utils.logging import configure_logging


settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    default_response_class=ORJSONResponse,
)


@app.middleware("http")
async def request_context_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    request_id = request.headers.get("x-request-id", str(uuid4()))
    started_at = time.perf_counter()
    request.state.request_id = request_id

    response = await call_next(request)
    duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
    response.headers["x-request-id"] = request_id

    logger.info(
        "request_completed",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
        },
    )
    return response


@app.exception_handler(VideoValidationError)
async def video_validation_exception_handler(
    request: Request,
    exc: VideoValidationError,
) -> ORJSONResponse:
    return _error_response(request, exc, status_code=422)


@app.exception_handler(AIResponseValidationError)
async def ai_response_validation_exception_handler(
    request: Request,
    exc: AIResponseValidationError,
) -> ORJSONResponse:
    return _error_response(request, exc, status_code=502)


@app.exception_handler(OpenAIAnalysisError)
async def openai_exception_handler(
    request: Request,
    exc: OpenAIAnalysisError,
) -> ORJSONResponse:
    return _error_response(request, exc, status_code=502)


@app.exception_handler(ExternalProcessError)
async def external_process_exception_handler(
    request: Request,
    exc: ExternalProcessError,
) -> ORJSONResponse:
    return _error_response(request, exc, status_code=500)


@app.exception_handler(VideoEngineError)
async def engine_exception_handler(
    request: Request,
    exc: VideoEngineError,
) -> ORJSONResponse:
    return _error_response(request, exc, status_code=500)


@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> ORJSONResponse:
    return ORJSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "request_validation_error",
                "message": "Invalid request payload.",
                "details": exc.errors(),
                "request_id": getattr(request.state, "request_id", None),
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> ORJSONResponse:
    logger.exception(
        "unhandled_exception",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "path": request.url.path,
        },
    )
    return ORJSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_server_error",
                "message": "Unexpected processing error.",
                "request_id": getattr(request.state, "request_id", None),
            }
        },
    )


def _error_response(
    request: Request,
    exc: VideoEngineError,
    status_code: int,
) -> ORJSONResponse:
    logger.warning(
        "handled_error",
        extra={
            "request_id": getattr(request.state, "request_id", None),
            "error_code": exc.code,
            "path": request.url.path,
        },
    )
    content: dict[str, Any] = {
        "error": {
            "code": exc.code,
            "message": exc.message,
            "request_id": getattr(request.state, "request_id", None),
        }
    }
    if exc.details:
        content["error"]["details"] = exc.details
    return ORJSONResponse(status_code=status_code, content=content)


app.include_router(router)

