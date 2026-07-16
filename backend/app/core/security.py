"""安全工具：JWT 令牌签发/校验与 bcrypt 密码哈希。

说明：passlib 1.7.x 与 bcrypt>=4.1 的 backend 探测不兼容，故直接调用 bcrypt 库，
生成的 $2b$ 哈希与 passlib 格式一致，可被标准 bcrypt 校验。
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Literal

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings

TokenType = Literal["access", "refresh"]
RoleType = Literal["yama", "judge", "ghost", "user"]


def _create_token(sub: str | int, type: str, role: str, expires_delta: timedelta) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(sub),
        "type": type,
        "role": role,
        "iat": now,
        "exp": now + expires_delta,
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def create_access_token(sub: str | int, type: str, role: str) -> str:
    """签发访问令牌（短期）。"""
    return _create_token(
        sub, type, role, timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )


def create_refresh_token(sub: str | int, type: str, role: str) -> str:
    """签发刷新令牌（长期）。"""
    return _create_token(
        sub, type, role, timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )


def verify_token(token: str) -> dict[str, Any]:
    """校验令牌并返回 payload；无效/过期时抛出 AuthError。"""
    from app.core.exceptions import AuthError

    try:
        return jwt.decode(
            token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM]
        )
    except JWTError as exc:
        raise AuthError(message="无效或过期的令牌") from exc


def hash_password(password: str) -> str:
    """使用 bcrypt 生成密码哈希。"""
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, hashed: str) -> bool:
    """校验明文密码与 bcrypt 哈希是否匹配。"""
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
    except (ValueError, TypeError):
        return False
