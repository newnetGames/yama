"""管理员端路由：登录 + 寿命调整 + 勾魂任务 + 功德管理 + 日志/列表查询。

权限模型（见 02-merit-economy-system.md AC-006）：
- 阎王(yama)：可读写（调整寿命/功德）
- 判官(judge)：仅只读（查看日志与列表），任何 PUT 调整接口返回 40301
故所有 PUT 调整接口使用 require_yama()，GET 查询接口使用 require_admin()。
"""

from datetime import datetime

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, require_admin, require_yama
from app.core.database import get_db
from app.schemas.auth import LoginRequest, TokenResponse
from app.schemas.common import ApiResponse, PageResponse, success_response
from app.schemas.lifespan import LifespanAdjustRequest
from app.schemas.admin import DashboardStatsResponse
from app.schemas.log import LifespanLogResponse, MeritLogResponse
from app.schemas.merit import(
    GhostDetailResponse,
    GhostListItem,
    MeritAdjustRequest,
    MeritAdjustResponse,
    UserListItem,
)
from app.schemas.task import TaskResponse
from app.services.auth_service import login_admin
from app.services.lifespan_service import adjust_lifespan
from app.services.merit_service import (
    get_ghost_detail,
    get_lifespan_logs,
    get_merit_logs,
    list_ghosts,
    list_users,
    adjust_merit,
)
from app.services.stats_service import get_dashboard_stats
from app.services.task_service import get_all_tasks

admin_router = APIRouter()


def _parse_dt(value: str | None, is_end: bool = False) -> datetime | None:
    """将查询字符串解析为 datetime；仅日期(长度为10)时按整天补齐边界。"""
    if not value:
        return None
    try:
        if len(value) == 10:  # YYYY-MM-DD
            return datetime.fromisoformat(value + ("T23:59:59.999999" if is_end else "T00:00:00"))
        return datetime.fromisoformat(value)
    except ValueError:
        return None


@admin_router.post("/login", response_model=ApiResponse[TokenResponse])
async def login(
    body: LoginRequest, db: AsyncSession = Depends(get_db)
) -> ApiResponse[TokenResponse]:
    """管理员登录。"""
    token = await login_admin(db, body.username, body.password)
    return success_response(token)


@admin_router.get(
    "/dashboard", response_model=ApiResponse[DashboardStatsResponse]
)
async def dashboard(
    current: CurrentUser = Depends(require_admin()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[DashboardStatsResponse]:
    """数据看板统计（需 admin 认证）。"""
    data = await get_dashboard_stats(db)
    return success_response(DashboardStatsResponse(**data))


@admin_router.put(
    "/users/{user_id}/lifespan",
    response_model=ApiResponse[dict],
)
async def adjust_user_lifespan(
    user_id: int = Path(..., description="目标用户ID", gt=0),
    body: LifespanAdjustRequest = ...,
    current: CurrentUser = Depends(require_yama()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[dict]:
    """管理员调整用户寿命（仅阎王可操作，判官返回 40301）。"""
    result = await adjust_lifespan(
        db,
        user_id=user_id,
        delta=body.delta,
        operator_id=current.id,
        reason=body.reason,
    )
    return success_response(result)


@admin_router.put(
    "/users/{user_id}/merit",
    response_model=ApiResponse[MeritAdjustResponse],
)
async def adjust_user_merit(
    user_id: int = Path(..., description="目标用户ID", gt=0),
    body: MeritAdjustRequest = ...,
    current: CurrentUser = Depends(require_yama()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[MeritAdjustResponse]:
    """管理员调整用户功德（仅阎王可操作，判官返回 40301）。"""
    result = await adjust_merit(
        db, "user", user_id, body.delta, current.id, body.reason
    )
    return success_response(MeritAdjustResponse(**result))


@admin_router.put(
    "/ghosts/{ghost_id}/merit",
    response_model=ApiResponse[MeritAdjustResponse],
)
async def adjust_ghost_merit(
    ghost_id: int = Path(..., description="目标小鬼ID", gt=0),
    body: MeritAdjustRequest = ...,
    current: CurrentUser = Depends(require_yama()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[MeritAdjustResponse]:
    """管理员调整小鬼功德（仅阎王可操作，判官返回 40301）。"""
    result = await adjust_merit(
        db, "ghost", ghost_id, body.delta, current.id, body.reason
    )
    return success_response(MeritAdjustResponse(**result))


@admin_router.get(
    "/logs/lifespan",
    response_model=ApiResponse[PageResponse[LifespanLogResponse]],
)
async def lifespan_logs(
    user_id: int | None = Query(None, description="按用户ID筛选"),
    start: str | None = Query(None, description="起始时间 YYYY-MM-DD 或 ISO8601"),
    end: str | None = Query(None, description="结束时间 YYYY-MM-DD 或 ISO8601"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current: CurrentUser = Depends(require_admin()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[PageResponse[LifespanLogResponse]]:
    """寿命变更日志查询（后管，支持 user_id / 时间范围，需 admin 认证）。"""
    data = await get_lifespan_logs(
        db, user_id, _parse_dt(start), _parse_dt(end, is_end=True), page, page_size
    )
    return success_response(data)


@admin_router.get(
    "/logs/merit",
    response_model=ApiResponse[PageResponse[MeritLogResponse]],
)
async def merit_logs(
    target_type: str | None = Query(None, description="目标类型：user / ghost"),
    target_id: int | None = Query(None, description="目标ID"),
    start: str | None = Query(None, description="起始时间 YYYY-MM-DD 或 ISO8601"),
    end: str | None = Query(None, description="结束时间 YYYY-MM-DD 或 ISO8601"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current: CurrentUser = Depends(require_admin()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[PageResponse[MeritLogResponse]]:
    """功德变更日志查询（后管，支持 target / 时间范围，需 admin 认证）。"""
    data = await get_merit_logs(
        db,
        target_type,
        target_id,
        _parse_dt(start),
        _parse_dt(end, is_end=True),
        page,
        page_size,
    )
    return success_response(data)


@admin_router.get(
    "/ghosts", response_model=ApiResponse[PageResponse[GhostListItem]]
)
async def ghosts(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current: CurrentUser = Depends(require_admin()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[PageResponse[GhostListItem]]:
    """小鬼列表（后管，含功德、等级、完成任务数，需 admin 认证）。"""
    data = await list_ghosts(db, page, page_size)
    return success_response(data)


@admin_router.get(
    "/ghosts/{ghost_id}", response_model=ApiResponse[GhostDetailResponse]
)
async def ghost_detail(
    ghost_id: int = Path(..., description="小鬼ID", gt=0),
    page: int = Query(1, ge=1, description="任务分页页码"),
    page_size: int = Query(20, ge=1, le=100, description="任务分页每页数量"),
    current: CurrentUser = Depends(require_admin()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[GhostDetailResponse]:
    """小鬼详情（后管，含任务记录，需 admin 认证）。"""
    data = await get_ghost_detail(db, ghost_id, page, page_size)
    return success_response(data)


@admin_router.get(
    "/users", response_model=ApiResponse[PageResponse[UserListItem]]
)
async def users(
    status: int | None = Query(None, description="状态筛选：1=活跃 2=待勾魂 3=已死亡 4=封禁"),
    identity_type: int | None = Query(None, description="身份类型筛选：1=人类 2=动物 3=植物 4=微生物"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current: CurrentUser = Depends(require_admin()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[PageResponse[UserListItem]]:
    """用户列表（后管，支持 status / identity_type 筛选，需 admin 认证）。"""
    data = await list_users(db, status, identity_type, page, page_size)
    return success_response(data)


@admin_router.get("/tasks", response_model=ApiResponse[PageResponse[TaskResponse]])
async def list_tasks(
    status: str | None = Query(None, description="任务状态筛选：pending/claimed/completed/failed"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    current: CurrentUser = Depends(require_admin()),
    db: AsyncSession = Depends(get_db),
) -> ApiResponse[PageResponse[TaskResponse]]:
    """勾魂任务列表（后管端，支持状态筛选，需 admin 认证）。"""
    filters = {"status": status} if status else {}
    data = await get_all_tasks(db, filters, page, page_size)
    return success_response(data)
