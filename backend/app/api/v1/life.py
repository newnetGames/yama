"""人生用户端路由：注册 / 登录。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_life_user
from app.core.database import get_db
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    RegisterResponse,
    TokenResponse,
)
from app.schemas.common import ApiResponse, success_response
from app.schemas.lifespan import LifespanResponse
from app.schemas.merit import ProfileResponse
from app.services.auth_service import login_life_user, register_life_user
from app.services.lifespan_service import get_lifespan
from app.services.merit_service import get_life_profile

life_router = APIRouter()


@life_router.post("/register", response_model=ApiResponse[RegisterResponse])
async def register(
    body: RegisterRequest, db: AsyncSession = Depends(get_db)
) -> ApiResponse[RegisterResponse]:
    """人生用户注册：随机生成身份与寿命并返回。"""
    user, identity_name = await register_life_user(db, body.username, body.password)
    return success_response(
        RegisterResponse(
            id=user.id,
            username=user.username,
            identity_type=user.identity_type,
            identity_name=identity_name,
            lifespan=user.lifespan,
            merit=user.merit,
        )
    )


@life_router.post("/login", response_model=ApiResponse[TokenResponse])
async def login(
    body: LoginRequest, db: AsyncSession = Depends(get_db)
) -> ApiResponse[TokenResponse]:
    """人生用户登录。"""
    token = await login_life_user(db, body.username, body.password)
    return success_response(token)


@life_router.get("/lifespan", response_model=ApiResponse[LifespanResponse])
async def lifespan(
    current: object = Depends(require_life_user()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[LifespanResponse]:
    """查询当前人生用户的剩余寿命与身份信息（需 life 用户认证）。"""
    data = await get_lifespan(db, current.id)
    return success_response(LifespanResponse(**data))


@life_router.get("/profile", response_model=ApiResponse[ProfileResponse])
async def profile(
    current: object = Depends(require_life_user()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[ProfileResponse]:
    """查询当前人生用户的个人信息（含功德、身份、寿命、状态，需 life 用户认证）。"""
    data = await get_life_profile(db, current.id)
    return success_response(ProfileResponse(**data))
