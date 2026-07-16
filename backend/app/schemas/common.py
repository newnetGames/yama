"""通用 API 响应模型与构造工具。"""

from datetime import datetime, timezone
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一响应包络。

    - code: 业务码，0 表示成功，非 0 为错误码（如 40401）
    - message: 提示信息
    - data: 业务数据，可为 None
    - timestamp: ISO8601 UTC 时间戳
    """

    code: int = 0
    message: str = "success"
    data: T | None = None
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class PageResponse(BaseModel, Generic[T]):
    """分页数据（作为 ApiResponse.data 使用）。"""

    items: list[T] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 20
    total_pages: int = 0


def success_response(
    data: T | None = None, message: str = "success", code: int = 0
) -> ApiResponse[T]:
    """快速构造成功响应。"""
    return ApiResponse(code=code, message=message, data=data)


def error_response(code: int, message: str, data=None) -> ApiResponse:
    """快速构造错误响应。"""
    return ApiResponse(code=code, message=message, data=data)
