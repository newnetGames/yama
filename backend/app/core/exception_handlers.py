"""全局异常处理器：统一返回 {code, message, data, timestamp} 包络。"""

import logging
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import BizError

logger = logging.getLogger("yama.exceptions")


def _envelope(code: int, message: str, data=None) -> dict:
    return {
        "code": code,
        "message": message,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


async def biz_error_handler(request: Request, exc: BizError) -> JSONResponse:
    """业务异常 -> 统一包络。"""
    return JSONResponse(status_code=200, content=_envelope(exc.code, exc.message))


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """HTTP 异常（如 404/401/403）-> 统一包络，HTTP 状态码映射为 code。"""
    return JSONResponse(status_code=200, content=_envelope(exc.status_code, str(exc.detail)))


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """请求参数校验失败 -> 统一包络，错误码归入参数校验区间（40001）。"""
    return JSONResponse(
        status_code=200,
        content=_envelope(40001, "请求参数校验失败", exc.errors()),
    )


async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    """未捕获异常 -> 50000，记录日志避免信息泄露。"""
    logger.exception("未处理的异常: %s", exc)
    return JSONResponse(status_code=200, content=_envelope(50000, "服务器内部错误"))


def register_exception_handlers(app: FastAPI) -> None:
    """将全部异常处理器注册到 FastAPI 应用。"""
    app.add_exception_handler(BizError, biz_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
