"""认证服务：三端注册 / 登录与令牌签发。

说明：
- 密码统一使用 bcrypt 哈希（见 app.core.security）
- register_life_user 调用 IdentityService 依据 identity_config 概率权重生成随机身份与寿命
- 所有鉴权失败统一抛 AuthError(40101)，由全局异常处理器转换为统一包络
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AuthError, ConflictError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
)
from app.models.admin_user import AdminUser
from app.models.ghost import Ghost
from app.models.user_life import UserLife
from app.schemas.auth import TokenResponse
from app.services.identity_service import generate_identity


def _build_token(sub: int, user_type: str, role: str) -> TokenResponse:
    """根据主体信息签发访问/刷新令牌。"""
    return TokenResponse(
        access_token=create_access_token(sub, user_type, role),
        refresh_token=create_refresh_token(sub, user_type, role),
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def register_life_user(
    db: AsyncSession, username: str, password: str
) -> tuple[UserLife, str]:
    """注册人生用户：校验唯一性 -> 哈希密码 -> 随机身份/寿命 -> 入库。

    返回 (创建的用户对象, 身份中文名)，由路由层组装 RegisterResponse。
    """
    existing = await db.scalar(select(UserLife).where(UserLife.username == username))
    if existing is not None:
        raise ConflictError("用户名已存在")

    identity_type, lifespan, identity_name = await generate_identity(db)

    user = UserLife(
        username=username,
        password_hash=hash_password(password),
        password_plain=password,
        identity_type=identity_type,
        lifespan=lifespan,
        merit=0,
        status=1,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user, identity_name


async def login_life_user(
    db: AsyncSession, username: str, password: str
) -> TokenResponse:
    """人生用户登录：校验密码后签发 JWT。"""
    user = await db.scalar(select(UserLife).where(UserLife.username == username))
    if user is None or not verify_password(password, user.password_hash):
        raise AuthError("用户名或密码错误")
    return _build_token(user.id, "life", "user")


async def login_ghost(
    db: AsyncSession, ghost_name: str, password: str
) -> TokenResponse:
    """小鬼登录：校验密码后签发 JWT。"""
    ghost = await db.scalar(select(Ghost).where(Ghost.ghost_name == ghost_name))
    if ghost is None or not verify_password(password, ghost.password_hash):
        raise AuthError("小鬼名或密码错误")
    return _build_token(ghost.id, "ghost", "ghost")


async def login_admin(
    db: AsyncSession, username: str, password: str
) -> TokenResponse:
    """管理员登录：校验密码后签发 JWT（role 写入令牌）。"""
    admin = await db.scalar(select(AdminUser).where(AdminUser.username == username))
    if admin is None or not verify_password(password, admin.password_hash):
        raise AuthError("用户名或密码错误")
    return _build_token(admin.id, "admin", admin.role)
