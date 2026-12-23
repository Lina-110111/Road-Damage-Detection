"""统一异常与异常处理器。

所有错误响应统一为 {"code": ..., "message": ..., "timestamp": ...}。
"""
import logging
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def now_iso() -> str:
    """当前时间，ISO 8601 带时区偏移。"""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def error_body(code: str, message: str) -> dict:
    return {"code": code, "message": message, "timestamp": now_iso()}


class AppError(Exception):
    """业务异常，由统一处理器转换为标准错误响应。"""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


async def _app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=error_body(exc.code, exc.message))


async def _validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    if errors:
        first = errors[0]
        location = ".".join(str(item) for item in first.get("loc", []))
        message = first.get("msg", "请求参数不合法")
        if location:
            message = f"{message}（参数：{location}）"
    else:
        message = "请求参数不合法"
    return JSONResponse(status_code=422, content=error_body("VALIDATION_ERROR", message))


async def _http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(f"HTTP_{exc.status_code}", str(exc.detail)),
    )


async def _unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("未处理异常：%s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500, content=error_body("INTERNAL_ERROR", "服务器内部错误")
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(Exception, _unhandled_error_handler)
