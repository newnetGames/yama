"""勾魂任务服务层。

- generate_soul_task: 寿命归零时生成勾魂任务（防重复 + 用户状态置 2）
- get_pending_tasks / get_my_tasks / get_all_tasks: 分页查询
- claim_task: 小鬼领取（行锁 + 状态校验 + 单任务约束）
- complete_task: 小鬼完成（行锁任务 + 行锁小鬼 + 功德发放 + 日志 + 用户状态置 3）

事务边界与 02-database-design.md §4.3 伪代码一致：领取/完成均在事务内
SELECT ... FOR UPDATE → 更新 → 写日志 → COMMIT。
"""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.ghost import Ghost
from app.models.merit_log import MeritLog
from app.models.soul_harvest_task import SoulHarvestTask
from app.models.user_life import UserLife
from app.repositories.task_repo import (
    count_my_tasks,
    count_pending_tasks,
    create_task,
    get_by_id_for_update,
    get_my_tasks as repo_get_my_tasks,
    get_pending_tasks as repo_get_pending_tasks,
)
from app.schemas.common import PageResponse
from app.schemas.task import TaskResponse

DEFAULT_MERIT_REWARD: int = 10


async def generate_soul_task(
    db: AsyncSession, user_id: int, merit_reward: int = DEFAULT_MERIT_REWARD
) -> Optional[SoulHarvestTask]:
    """寿命归零时生成勾魂任务。

    防重复：若用户已有 pending/claimed 任务则跳过生成。
    更新 user_life.status = 2（待勾魂）。
    调用方负责提交事务（在 adjust_lifespan / daily_decay 同一事务内）。
    """
    existing = await db.scalar(
        select(SoulHarvestTask.id).where(
            SoulHarvestTask.user_id == user_id,
            SoulHarvestTask.status.in_(["pending", "claimed"]),
        )
    )
    if existing is not None:
        return None  # 已存在未完成任务，不重复生成

    task = await create_task(db, user_id, merit_reward)
    user = await db.get(UserLife, user_id)
    if user is not None:
        user.status = 2  # 待勾魂
    return task


async def _build_responses(
    db: AsyncSession, tasks: list[SoulHarvestTask]
) -> list[TaskResponse]:
    """将任务列表转为 TaskResponse，批量补查目标用户名（避免 N+1）。"""
    user_ids = [t.user_id for t in tasks]
    usernames: dict[int, str] = {}
    if user_ids:
        rows = await db.execute(
            select(UserLife.id, UserLife.username).where(UserLife.id.in_(user_ids))
        )
        usernames = {uid: uname for uid, uname in rows.all()}

    return [
        TaskResponse(
            id=t.id,
            user_id=t.user_id,
            user_username=usernames.get(t.user_id, ""),
            status=t.status,
            ghost_id=t.ghost_id,
            merit_reward=t.merit_reward,
            created_at=t.created_at,
            claimed_at=t.claimed_at,
            completed_at=t.completed_at,
        )
        for t in tasks
    ]


async def get_pending_tasks(
    db: AsyncSession, page: int = 1, page_size: int = 20
) -> PageResponse[TaskResponse]:
    """待领取任务列表（小鬼端看板）。"""
    tasks = await repo_get_pending_tasks(db, page, page_size)
    total = await count_pending_tasks(db)
    items = await _build_responses(db, tasks)
    total_pages = (total + page_size - 1) // page_size if total else 0
    return PageResponse(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


async def get_my_tasks(
    db: AsyncSession, ghost_id: int, page: int = 1, page_size: int = 20
) -> PageResponse[TaskResponse]:
    """某小鬼的任务列表（我的任务）。"""
    tasks = await repo_get_my_tasks(db, ghost_id, page, page_size)
    total = await count_my_tasks(db, ghost_id)
    items = await _build_responses(db, tasks)
    total_pages = (total + page_size - 1) // page_size if total else 0
    return PageResponse(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


async def get_all_tasks(
    db: AsyncSession,
    filters: Optional[dict] = None,
    page: int = 1,
    page_size: int = 20,
) -> PageResponse[TaskResponse]:
    """后管端任务列表（支持状态筛选）。"""
    filters = filters or {}
    status = filters.get("status")

    stmt = select(SoulHarvestTask)
    count_stmt = select(func.count()).select_from(SoulHarvestTask)
    if status:
        stmt = stmt.where(SoulHarvestTask.status == status)
        count_stmt = count_stmt.where(SoulHarvestTask.status == status)

    offset = max(0, (page - 1) * page_size)
    stmt = stmt.order_by(SoulHarvestTask.created_at.desc()).limit(page_size).offset(offset)

    tasks = list((await db.execute(stmt)).scalars().all())
    total = (await db.execute(count_stmt)).scalar() or 0
    items = await _build_responses(db, tasks)
    total_pages = (total + page_size - 1) // page_size if total else 0
    return PageResponse(
        items=items, total=total, page=page, page_size=page_size, total_pages=total_pages
    )


async def claim_task(
    db: AsyncSession, task_id: int, ghost_id: int
) -> SoulHarvestTask:
    """小鬼领取勾魂任务。

    事务边界：SELECT ... FOR UPDATE → 校验 → UPDATE status/ghost_id/claimed_at → COMMIT
    并发安全：行锁确保仅第一个领取者成功（其余拿到已非 pending 的行）。
    """
    task = await get_by_id_for_update(db, task_id)
    if task is None or task.status != "pending":
        raise ConflictError("任务不存在或已被领取")

    # E-003：小鬼同时只能持有 1 个进行中任务
    holding = await db.scalar(
        select(SoulHarvestTask.id).where(
            SoulHarvestTask.ghost_id == ghost_id,
            SoulHarvestTask.status.in_(["claimed"]),
        )
    )
    if holding is not None:
        raise ConflictError("你已持有进行中的任务，无法领取新任务")

    task.status = "claimed"
    task.ghost_id = ghost_id
    task.claimed_at = datetime.now(timezone.utc)
    await db.commit()
    return task


async def complete_task(
    db: AsyncSession, task_id: int, ghost_id: int
) -> SoulHarvestTask:
    """小鬼完成勾魂任务，发放功德并写日志。

    事务边界：行锁任务（校验归属+状态）→ 行锁小鬼（防功德并发）→ 更新任务 →
    更新功德 → 写 merit_log → 用户状态置 3 → COMMIT。
    """
    # 1. 行锁任务，验证归属与状态
    task = await get_by_id_for_update(db, task_id)
    if task is None or task.ghost_id != ghost_id or task.status != "claimed":
        raise ConflictError("任务不存在或状态不符")

    # 2. 行锁小鬼（防止功德并发更新）
    ghost_result = await db.execute(
        select(Ghost).where(Ghost.id == ghost_id).with_for_update()
    )
    ghost = ghost_result.scalar_one_or_none()
    if ghost is None:
        raise NotFoundError("小鬼不存在")

    # 3. 更新任务状态
    merit_before = ghost.total_merit
    merit_after = merit_before + task.merit_reward

    task.status = "completed"
    task.completed_at = datetime.now(timezone.utc)

    # 4. 更新小鬼功德
    ghost.total_merit = merit_after

    # 5. 写入功德变更日志
    db.add(
        MeritLog(
            target_type="ghost",
            target_id=ghost_id,
            change_type="task_complete",
            change_amount=task.merit_reward,
            merit_before=merit_before,
            merit_after=merit_after,
            task_id=task_id,
            operator_id=None,
            reason=f"完成任务 #{task_id}",
        )
    )

    # 6. 更新目标用户状态为已死亡（3）并记录死亡时间
    user = await db.get(UserLife, task.user_id)
    if user is not None:
        user.status = 3  # 已死亡
        user.death_time = datetime.now(timezone.utc)

    await db.commit()
    return task
