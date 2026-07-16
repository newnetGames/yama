"""小鬼仓储层：封装 ghost 表的数据访问。

- list_ghosts: 分页列出小鬼（按功德倒序），供后管列表
- count_ghosts: 统计小鬼总数
- get_by_id: 按主键查询（不存在抛 NotFoundError）
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.ghost import Ghost


async def list_ghosts(
    db: AsyncSession, page: int = 1, page_size: int = 20
) -> list[Ghost]:
    """分页列出小鬼，按累计功德倒序。"""
    offset = max(0, (page - 1) * page_size)
    result = await db.execute(
        select(Ghost)
        .order_by(Ghost.total_merit.desc())
        .limit(page_size)
        .offset(offset)
    )
    return list(result.scalars().all())


async def count_ghosts(db: AsyncSession) -> int:
    """统计小鬼总数（分页用）。"""
    total = await db.scalar(select(func.count()).select_from(Ghost))
    return total or 0


async def get_by_id(db: AsyncSession, ghost_id: int) -> Ghost:
    """按主键查询小鬼；不存在时抛 NotFoundError(40401)。"""
    ghost = await db.get(Ghost, ghost_id)
    if ghost is None:
        raise NotFoundError("小鬼不存在")
    return ghost
