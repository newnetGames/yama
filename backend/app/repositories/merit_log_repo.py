"""功德变更日志仓储层：封装 merit_log 的数据访问。

- get_by_target: 按目标（target_type + target_id）查询，按时间倒序
- get_by_date_range: 按创建时间范围查询
- get_by_operator: 按操作者查询
- 每个查询配套 count_* 供分页使用
"""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.merit_log import MeritLog


async def get_by_target(
    db: AsyncSession, target_type: str, target_id: int, page: int = 1, page_size: int = 20
) -> list[MeritLog]:
    """按目标实体查询功德变更日志，按创建时间倒序。"""
    offset = max(0, (page - 1) * page_size)
    result = await db.execute(
        select(MeritLog)
        .where(MeritLog.target_type == target_type, MeritLog.target_id == target_id)
        .order_by(MeritLog.created_at.desc())
        .limit(page_size)
        .offset(offset)
    )
    return list(result.scalars().all())


async def count_by_target(db: AsyncSession, target_type: str, target_id: int) -> int:
    """统计某目标的功德变更日志总数。"""
    total = await db.scalar(
        select(func.count())
        .select_from(MeritLog)
        .where(MeritLog.target_type == target_type, MeritLog.target_id == target_id)
    )
    return total or 0


async def get_by_date_range(
    db: AsyncSession,
    start: datetime | None = None,
    end: datetime | None = None,
    page: int = 1,
    page_size: int = 20,
) -> list[MeritLog]:
    """按创建时间范围查询功德变更日志（start/end 为 None 表示不限制该边界）。"""
    stmt = select(MeritLog)
    if start is not None:
        stmt = stmt.where(MeritLog.created_at >= start)
    if end is not None:
        stmt = stmt.where(MeritLog.created_at <= end)
    offset = max(0, (page - 1) * page_size)
    stmt = stmt.order_by(MeritLog.created_at.desc()).limit(page_size).offset(offset)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def count_by_date_range(
    db: AsyncSession, start: datetime | None = None, end: datetime | None = None
) -> int:
    """统计时间范围内的功德变更日志总数。"""
    stmt = select(func.count()).select_from(MeritLog)
    if start is not None:
        stmt = stmt.where(MeritLog.created_at >= start)
    if end is not None:
        stmt = stmt.where(MeritLog.created_at <= end)
    return (await db.scalar(stmt)) or 0


async def get_by_operator(
    db: AsyncSession, operator_id: int, page: int = 1, page_size: int = 20
) -> list[MeritLog]:
    """按操作者查询功德变更日志，按创建时间倒序。"""
    offset = max(0, (page - 1) * page_size)
    result = await db.execute(
        select(MeritLog)
        .where(MeritLog.operator_id == operator_id)
        .order_by(MeritLog.created_at.desc())
        .limit(page_size)
        .offset(offset)
    )
    return list(result.scalars().all())


async def count_by_operator(db: AsyncSession, operator_id: int) -> int:
    """统计某操作者的功德变更日志总数。"""
    total = await db.scalar(
        select(func.count())
        .select_from(MeritLog)
        .where(MeritLog.operator_id == operator_id)
    )
    return total or 0
