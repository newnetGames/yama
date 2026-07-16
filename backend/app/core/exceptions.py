"""业务异常定义。

约定：业务错误通过 BizError 及其子类抛出，由全局异常处理器统一转换为
{code, message, data, timestamp} 响应包络。
"""

from typing import Optional


class BizError(Exception):
    """业务异常基类。"""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(message)


class NotFoundError(BizError):
    """资源不存在（40401）。"""

    def __init__(self, message: str = "资源不存在"):
        super().__init__(40401, message)


class AuthError(BizError):
    """认证失败（40101）。"""

    def __init__(self, message: str = "认证失败"):
        super().__init__(40101, message)


class PermissionError(BizError):
    """权限不足（40301）。"""

    def __init__(self, message: str = "权限不足"):
        super().__init__(40301, message)


class ConflictError(BizError):
    """资源冲突（40901）。"""

    def __init__(self, message: str = "资源冲突"):
        super().__init__(40901, message)
