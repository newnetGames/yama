"""勾魂任务仓储层：封装 soul_harvest_task 的数据访问。

- create_task: 创建一条待领取任务（pending）
- get_pending_tasks: 查询待领取任务（status=pending ORDER BY created_at）
- get_by_id_for_update: 行锁查询单条任务（SELECT ... FOR UPDATE）
- get_my_tasks: 查询某小鬼的任务列表
- update_status: 更新任务状态（及可选 ghost_id），用于后管操作
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.soul_harvest_task import SoulHarvestTask

DEFAULT_MERIT_REWARD: int = 10


async def create_task(
    db: AsyncSession, user_id: int, merit_reward: int = DEFAULT_MERIT_REWARD
) -> SoulHarvestTask:
    """创建一条待领取的勾魂任务（status=pending）。调用方负责提交事务。"""
    task = SoulHarvestTask(
        user_id=user_id,
        status="pending",
        merit_reward=merit_reward,
    )
    db.add(task)
    return task


async def get_pending_tasks(
    db: AsyncSession, page: int = 1, page_size: int = 20
) -> list[SoulHarvestTask]:
    """查询待领取任务，按创建时间升序（先生成先领取）。"""
    offset = max(0, (page - 1) * page_size)
    result = await db.execute(
        select(SoulHarvestTask)
        .where(SoulHarvestTask.status == "pending")
        .order_by(SoulHarvestTask.created_at.asc())
        .limit(page_size)
        .offset(offset)
    )
    return list(result.scalars().all())


async def count_pending_tasks(db: AsyncSession) -> int:
    """统计待领取任务总数（分页用）。"""
    total = await db.scalar(
        select(func.count())
        .select_from(SoulHarvestTask)
        .where(SoulHarvestTask.status == "pending")
    )
    return total or 0


async def get_by_id_for_update(
    db: AsyncSession, task_id: int
) -> SoulHarvestTask | None:
    """行锁查询单条任务（SELECT ... FOR UPDATE），用于领取/完成的事务边界内。"""
    result = await db.execute(
        select(SoulHarvestTask)
        .where(SoulHarvestTask.id == task_id)
        .with_for_update()
    )
    return result.scalar_one_or_none()


async def get_my_tasks(
    db: AsyncSession, ghost_id: int, page: int = 1, page_size: int = 20
) -> list[SoulHarvestTask]:
    """查询某小鬼的任务列表，按创建时间降序。"""
    offset = max(0, (page - 1) * page_size)
    result = await db.execute(
        select(SoulHarvestTask)
        .where(SoulHarvestTask.ghost_id == ghost_id)
        .order_by(SoulHarvestTask.created_at.desc())
        .limit(page_size)
        .offset(offset)
    )
    return list(result.scalars().all())


async def count_my_tasks(db: AsyncSession, ghost_id: int) -> int:
    """统计某小鬼的任务总数（分页用）。"""
    total = await db.scalar(
        select(func.count())
        .select_from(SoulHarvestTask)
        .where(SoulHarvestTask.ghost_id == ghost_id)
    )
    return total or 0


async def update_status(
    db: AsyncSession, task_id: int, status: str, ghost_id: int | None = None
) -> SoulHarvestTask:
    """更新任务状态（及可选 ghost_id）。调用方负责提交事务。"""
    task = await db.get(SoulHarvestTask, task_id)
    if task is None:
        raise NotFoundError("任务不存在")
    task.status = status
    if ghost_id is not None:
        task.ghost_id = ghost_id
    return task


async def count_completed_by_ghost(db: AsyncSession, ghost_id: int) -> int:
    """统计某小鬼已完成的任务数。"""
    total = await db.scalar(
        select(func.count())
        .select_from(SoulHarvestTask)
        .where(SoulHarvestTask.ghost_id == ghost_id, SoulHarvestTask.status == "completed")
    )
    return total or 0


async def count_completed_grouped(db: AsyncSession, ghost_ids: list[int]) -> dict[int, int]:
    """批量统计多个小鬼的已完成任务数，返回 {ghost_id: count}。"""
    if not ghost_ids:
        return {}
    rows = await db.execute(
        select(SoulHarvestTask.ghost_id, func.count())
        .where(
            SoulHarvestTask.ghost_id.in_(ghost_ids),
            SoulHarvestTask.status == "completed",
        )
        .group_by(SoulHarvestTask.ghost_id)
    )
    return {gid: cnt for gid, cnt in rows.all()}
