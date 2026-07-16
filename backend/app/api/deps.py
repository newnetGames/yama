"""认证依赖：解析 JWT、提取当前用户、按端/角色鉴权。

- get_current_user: 解析 Bearer 令牌，返回 CurrentUser(id, type, role)
- require_life_user / require_ghost_user / require_admin / require_yama:
  依赖工厂，返回校验 type / role 的依赖函数，鉴权失败时抛 PermissionError(40301)
"""

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel

from app.core.exceptions import AuthError, PermissionError
from app.core.security import verify_token

# tokenUrl 仅用于 OpenAPI 文档展示，不要求真实存在
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/life/login", auto_error=True)


class CurrentUser(BaseModel):
    """当前登录用户（来自 JWT 载荷）。"""

    id: int
    type: str  # life / ghost / admin
    role: str  # user / ghost / yama / judge


async def get_current_user(token: str = Depends(oauth2_scheme)) -> CurrentUser:
    """解析 JWT 并返回当前用户；令牌无效/缺失时抛 AuthError(40101)。"""
    payload = verify_token(token)
    sub = payload.get("sub")
    user_type = payload.get("type")
    role = payload.get("role")
    if sub is None or user_type is None:
        raise AuthError("无效的令牌载荷")
    return CurrentUser(id=int(sub), type=user_type, role=role or "")


def require_life_user():
    """仅允许人生用户（type=life）访问。"""

    async def _dep(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current.type != "life":
            raise PermissionError("仅人生用户可访问")
        return current

    return _dep


def require_ghost_user():
    """仅允许小鬼（type=ghost）访问。"""

    async def _dep(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current.type != "ghost":
            raise PermissionError("仅小鬼可访问")
        return current

    return _dep


def require_admin():
    """仅允许管理员（type=admin）访问。"""

    async def _dep(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current.type != "admin":
            raise PermissionError("仅管理员可访问")
        return current

    return _dep


def require_yama():
    """仅允许阎王（type=admin 且 role=yama）访问。"""

    async def _dep(current: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if current.type != "admin" or current.role != "yama":
            raise PermissionError("仅阎王可访问")
        return current

    return _dep
