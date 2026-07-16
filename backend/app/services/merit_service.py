"""功德经济服务层。

- get_ghost_merit: 小鬼功德 + 等级 + 排行
- get_life_merit / get_life_profile: 人生用户功德与个人信息
- adjust_merit: 管理员调整功德（行锁目标 + 同一事务写日志，支持下限 0 / 上限 999999）
- get_merit_logs / get_lifespan_logs: 后管审计日志查询（补查 operator_name）
- list_ghosts / get_ghost_detail / list_users: 后管列表与详情

功德账户约束见 02-merit-economy-system.md：
- 最小值 0（E-001：扣减不足时扣至 0）
- 最大值 999999（E-004：超出部分不发放）
- 变更与日志必须在同一事务（E-006）
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BizError, NotFoundError
from app.models.admin_user import AdminUser
from app.models.ghost import Ghost
from app.models.lifespan_log import LifespanLog
from app.models.merit_log import MeritLog
from app.models.user_life import UserLife
from app.repositories.ghost_repo import (
    count_ghosts,
    get_by_id as get_ghost_by_id,
    list_ghosts as repo_list_ghosts,
)
from app.repositories.lifespan_log_repo import (
    count_by_date_range as lifespan_count_by_date,
    count_by_operator as lifespan_count_by_operator,
    count_by_user,
    get_by_date_range as lifespan_get_by_date,
    get_by_operator as lifespan_get_by_operator,
    get_by_user,
)
from app.repositories.merit_log_repo import (
    count_by_date_range as merit_count_by_date,
    count_by_operator as merit_count_by_operator,
    count_by_target,
    get_by_date_range as merit_get_by_date,
    get_by_operator as merit_get_by_operator,
    get_by_target,
)
from app.repositories.task_repo import (
    count_completed_by_ghost,
    count_completed_grouped,
)
from app.repositories.user_life_repo import list_users as repo_list_users
from app.schemas.common import PageResponse
from app.schemas.log import LifespanLogResponse, MeritLogResponse
from app.schemas.merit import (
    GhostDetailResponse,
    GhostListItem,
    GhostMeritResponse,
    LifeMeritResponse,
    ProfileResponse,
    UserListItem,
)
from app.services.identity_service import get_identity_name_map
from app.services.task_service import get_my_tasks

# 功德上下限（见 GDD 2.1 / 公式）
MERIT_MIN: int = 0
MERIT_MAX: int = 999999

# target_type -> (模型, 功德字段名)
_TARGET_MAP: dict[str, tuple[type, str]] = {
    "user": (UserLife, "merit"),
    "ghost": (Ghost, "total_merit"),
}


async def _resolve_operator_names(
    db: AsyncSession, operator_ids: set
) -> dict[int, str]:
    """批量解析 operator_id -> admin username（系统操作 None 不解析）。"""
    ids = [i for i in operator_ids if i is not None]
    if not ids:
        return {}
    rows = await db.execute(
        select(AdminUser.id, AdminUser.username).where(AdminUser.id.in_(ids))
    )
    return {uid: uname for uid, uname in rows.all()}


async def get_ghost_merit(db: AsyncSession, ghost_id: int) -> dict:
    """查询小鬼功德、等级与排行。

    rank = 功德高于当前小鬼的小鬼数量 + 1（1 为最高）。
    """
    ghost = await db.get(Ghost, ghost_id)
    if ghost is None:
        raise NotFoundError("小鬼不存在")
    higher = (
        await db.scalar(
            select(func.count())
            .select_from(Ghost)
            .where(Ghost.total_merit > ghost.total_merit)
        )
        or 0
    )
    return {
        "total_merit": ghost.total_merit,
        "level": ghost.level,
        "rank": higher + 1,
    }


async def get_life_merit(db: AsyncSession, user_id: int) -> dict:
    """查询人生用户功德、身份类型与身份名。"""
    user = await db.get(UserLife, user_id)
    if user is None:
        raise NotFoundError("用户不存在")
    identity_map = await get_identity_name_map(db)
    return {
        "merit": user.merit,
        "identity_type": user.identity_type,
        "identity_name": identity_map.get(user.identity_type, f"未知({user.identity_type})"),
    }


async def get_life_profile(db: AsyncSession, user_id: int) -> dict:
    """查询人生用户个人信息（含功德、身份、寿命、状态）。"""
    user = await db.get(UserLife, user_id)
    if user is None:
        raise NotFoundError("用户不存在")
    identity_map = await get_identity_name_map(db)
    return {
        "id": user.id,
        "username": user.username,
        "identity_type": user.identity_type,
        "identity_name": identity_map.get(user.identity_type, f"未知({user.identity_type})"),
        "lifespan": user.lifespan,
        "merit": user.merit,
        "status": user.status,
    }


async def adjust_merit(
    db: AsyncSession,
    target_type: str,
    target_id: int,
    delta: int,
    operator_id: int,
    reason: str,
) -> dict:
    """管理员调整功德，整段在同一事务内完成。

    流程：
      1. SELECT ... FOR UPDATE 行锁目标（user_life 或 ghost）
      2. 计算 after = before + delta，并夹取到 [0, 999999]
      3. 更新功德字段
      4. 写入 merit_log（change_type='manual_adjust'）
      5. 提交事务

    边界：E-001 扣减不足扣至 0；E-004 超出上限封顶 999999；
    变更量与日志写入同一事务（E-006）。
    """
    mapping = _TARGET_MAP.get(target_type)
    if mapping is None:
        raise BizError(40001, "无效的功德目标类型（应为 user 或 ghost）")
    model, attr = mapping

    result = await db.execute(
        select(model).where(model.id == target_id).with_for_update()
    )
    entity = result.scalar_one_or_none()
    if entity is None:
        raise NotFoundError("功德目标不存在")

    before: int = getattr(entity, attr)
    after = before + delta
    if after < MERIT_MIN:
        after = MERIT_MIN
    elif after > MERIT_MAX:
        after = MERIT_MAX
    change_amount = after - before
    setattr(entity, attr, after)

    db.add(
        MeritLog(
            target_type=target_type,
            target_id=target_id,
            change_type="manual_adjust",
            change_amount=change_amount,
            merit_before=before,
            merit_after=after,
            task_id=None,
            operator_id=operator_id,
            reason=reason or "",
        )
    )
    await db.commit()
    return {
        "target_type": target_type,
        "target_id": target_id,
        "merit_before": before,
        "merit_after": after,
        "change_amount": change_amount,
    }


async def get_merit_logs(
    db: AsyncSession,
    target_type: Optional[str] = None,
    target_id: Optional[int] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 20,
) -> PageResponse[MeritLogResponse]:
    """后管：功德变更日志查询（支持 target / 时间范围筛选）。"""
    stmt = select(MeritLog)
    count_stmt = select(func.count()).select_from(MeritLog)
    if target_type:
        stmt = stmt.where(MeritLog.target_type == target_type)
        count_stmt = count_stmt.where(MeritLog.target_type == target_type)
    if target_id is not None:
        stmt = stmt.where(MeritLog.target_id == target_id)
        count_stmt = count_stmt.where(MeritLog.target_id == target_id)
    if start is not None:
        stmt = stmt.where(MeritLog.created_at >= start)
        count_stmt = count_stmt.where(MeritLog.created_at >= start)
    if end is not None:
        stmt = stmt.where(MeritLog.created_at <= end)
        count_stmt = count_stmt.where(MeritLog.created_at <= end)

    offset = max(0, (page - 1) * page_size)
    stmt = stmt.order_by(MeritLog.created_at.desc()).limit(page_size).offset(offset)
    logs = list((await db.execute(stmt)).scalars().all())
    total = (await db.execute(count_stmt)).scalar() or 0
    total_pages = (total + page_size - 1) // page_size if total else 0
    return PageResponse(
        items=await _build_merit_logs(db, logs),
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


async def get_lifespan_logs(
    db: AsyncSession,
    user_id: Optional[int] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 20,
) -> PageResponse[LifespanLogResponse]:
    """后管：寿命变更日志查询（支持 user_id / 时间范围筛选）。"""
    stmt = select(LifespanLog)
    count_stmt = select(func.count()).select_from(LifespanLog)
    if user_id is not None:
        stmt = stmt.where(LifespanLog.user_id == user_id)
        count_stmt = count_stmt.where(LifespanLog.user_id == user_id)
    if start is not None:
        stmt = stmt.where(LifespanLog.created_at >= start)
        count_stmt = count_stmt.where(LifespanLog.created_at >= start)
    if end is not None:
        stmt = stmt.where(LifespanLog.created_at <= end)
        count_stmt = count_stmt.where(LifespanLog.created_at <= end)

    offset = max(0, (page - 1) * page_size)
    stmt = stmt.order_by(LifespanLog.created_at.desc()).limit(page_size).offset(offset)
    logs = list((await db.execute(stmt)).scalars().all())
    total = (await db.execute(count_stmt)).scalar() or 0
    total_pages = (total + page_size - 1) // page_size if total else 0
    return PageResponse(
        items=await _build_lifespan_logs(db, logs),
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


async def _build_merit_logs(
    db: AsyncSession, logs: list[MeritLog]
) -> list[MeritLogResponse]:
    names = await _resolve_operator_names(db, {l.operator_id for l in logs})
    return [
        MeritLogResponse(
            id=l.id,
            target_type=l.target_type,
            target_id=l.target_id,
            change_type=l.change_type,
            change_amount=l.change_amount,
            merit_before=l.merit_before,
            merit_after=l.merit_after,
            task_id=l.task_id,
            operator_name=names.get(l.operator_id, ""),
            reason=l.reason,
            created_at=l.created_at,
        )
        for l in logs
    ]


async def _build_lifespan_logs(
    db: AsyncSession, logs: list
) -> list[LifespanLogResponse]:
    names = await _resolve_operator_names(db, {l.operator_id for l in logs})
    return [
        LifespanLogResponse(
            id=l.id,
            user_id=l.user_id,
            change_type=l.change_type,
            change_amount=l.change_amount,
            lifespan_before=l.lifespan_before,
            lifespan_after=l.lifespan_after,
            operator_name=names.get(l.operator_id, ""),
            reason=l.reason,
            created_at=l.created_at,
        )
        for l in logs
    ]


async def get_ghost_merit_logs(
    db: AsyncSession, ghost_id: int, page: int = 1, page_size: int = 20
) -> PageResponse[MeritLogResponse]:
    """小鬼端：查询自身功德变更历史（target_type='ghost'）。"""
    logs = await get_by_target(db, "ghost", ghost_id, page, page_size)
    total = await count_by_target(db, "ghost", ghost_id)
    total_pages = (total + page_size - 1) // page_size if total else 0
    return PageResponse(
        items=await _build_merit_logs(db, logs),
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


async def list_ghosts(
    db: AsyncSession, page: int = 1, page_size: int = 20
) -> PageResponse[GhostListItem]:
    """后管：小鬼列表（含功德、等级、完成任务数）。"""
    ghosts = await repo_list_ghosts(db, page, page_size)
    total = await count_ghosts(db)
    counts = await count_completed_grouped(db, [g.id for g in ghosts])
    items = [
        GhostListItem(
            id=g.id,
            ghost_name=g.ghost_name,
            total_merit=g.total_merit,
            level=g.level,
            status=g.status,
            completed_task_count=counts.get(g.id, 0),
        )
        for g in ghosts
    ]
    total_pages = (total + page_size - 1) // page_size if total else 0
    return PageResponse(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


async def get_ghost_detail(
    db: AsyncSession, ghost_id: int, page: int = 1, page_size: int = 20
) -> GhostDetailResponse:
    """后管：小鬼详情（含已完成任务数 + 任务记录分页）。"""
    ghost = await get_ghost_by_id(db, ghost_id)
    completed = await count_completed_by_ghost(db, ghost_id)
    tasks = await get_my_tasks(db, ghost_id, page, page_size)
    return GhostDetailResponse(
        id=ghost.id,
        ghost_name=ghost.ghost_name,
        total_merit=ghost.total_merit,
        level=ghost.level,
        status=ghost.status,
        completed_task_count=completed,
        tasks=tasks,
    )


async def list_users(
    db: AsyncSession,
    status: Optional[int] = None,
    identity_type: Optional[int] = None,
    page: int = 1,
    page_size: int = 20,
) -> PageResponse[UserListItem]:
    """后管：用户列表（支持 status / identity_type 筛选）。"""
    users, total = await repo_list_users(db, status, identity_type, page, page_size)
    # 身份类型 -> 显示名 由 identity_config 表（数据库枚举）驱动，避免硬编码漂移
    identity_map = await get_identity_name_map(db)
    items = [
        UserListItem(
            id=u.id,
            username=u.username,
            password=u.password_plain or "",
            identity_type=u.identity_type,
            identity_name=identity_map.get(u.identity_type, f"未知({u.identity_type})"),
            lifespan=u.lifespan,
            merit=u.merit,
            status=u.status,
            created_at=u.created_at,
            death_time=u.death_time,
        )
        for u in users
    ]
    total_pages = (total + page_size - 1) // page_size if total else 0
    return PageResponse(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )
