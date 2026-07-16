"""小鬼端路由：登录 + 勾魂任务。"""

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_ghost_user
from app.core.database import get_db
from app.schemas.auth import LoginRequest, TokenResponse
from app.schemas.common import ApiResponse, PageResponse, success_response
from app.schemas.log import MeritLogResponse
from app.schemas.merit import GhostMeritResponse
from app.schemas.task import ClaimResponse, TaskResponse
from app.services.auth_service import login_ghost
from app.services.merit_service import get_ghost_merit, get_ghost_merit_logs
from app.services.task_service import claim_task, complete_task, get_my_tasks, get_pending_tasks

ghost_router = APIRouter()


@ghost_router.post("/login", response_model=ApiResponse[TokenResponse])
async def login(
    body: LoginRequest, db: AsyncSession = Depends(get_db)
) -> ApiResponse[TokenResponse]:
    """小鬼登录（username 字段传小鬼名）。"""
    token = await login_ghost(db, body.username, body.password)
    return success_response(token)


@ghost_router.get("/merit", response_model=ApiResponse[GhostMeritResponse])
async def merit(
    current: CurrentUser = Depends(require_ghost_user()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[GhostMeritResponse]:
    """小鬼查看自己的功德、等级与排行（需小鬼认证）。"""
    data = await get_ghost_merit(db, current.id)
    return success_response(GhostMeritResponse(**data))


@ghost_router.get("/tasks", response_model=ApiResponse[PageResponse[TaskResponse]])
async def list_pending_tasks(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current: CurrentUser = Depends(require_ghost_user()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[PageResponse[TaskResponse]]:
    """待领取任务列表（小鬼端看板，需小鬼认证）。"""
    data = await get_pending_tasks(db, page, page_size)
    return success_response(data)


@ghost_router.post(
    "/tasks/{task_id}/claim", response_model=ApiResponse[ClaimResponse]
)
async def claim(
    task_id: int = Path(..., description="任务ID", gt=0),
    current: CurrentUser = Depends(require_ghost_user()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[ClaimResponse]:
    """领取勾魂任务（需小鬼认证）。"""
    task = await claim_task(db, task_id, current.id)
    return success_response(
        ClaimResponse(task_id=task.id, status=task.status, message="领取成功")
    )


@ghost_router.post(
    "/tasks/{task_id}/complete", response_model=ApiResponse[ClaimResponse]
)
async def complete(
    task_id: int = Path(..., description="任务ID", gt=0),
    current: CurrentUser = Depends(require_ghost_user()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[ClaimResponse]:
    """完成勾魂任务并发放功德（需小鬼认证）。"""
    task = await complete_task(db, task_id, current.id)
    return success_response(
        ClaimResponse(task_id=task.id, status=task.status, message="完成任务，功德已发放")
    )


@ghost_router.get("/my-tasks", response_model=ApiResponse[PageResponse[TaskResponse]])
async def my_tasks(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current: CurrentUser = Depends(require_ghost_user()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[PageResponse[TaskResponse]]:
    """我的任务列表（需小鬼认证）。"""
    data = await get_my_tasks(db, current.id, page, page_size)
    return success_response(data)


@ghost_router.get(
    "/merit-logs", response_model=ApiResponse[PageResponse[MeritLogResponse]]
)
async def merit_logs(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current: CurrentUser = Depends(require_ghost_user()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[PageResponse[MeritLogResponse]]:
    """小鬼查看自身功德变更历史（需小鬼认证）。"""
    data = await get_ghost_merit_logs(db, current.id, page, page_size)
    return success_response(data)
