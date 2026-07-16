"""user_life 仓储层：封装用户寿命相关的数据访问。

- get_by_id: 按主键查询（不存在抛 NotFoundError）
- get_active_users: 查询 status=1 且 lifespan>0 的用户
- update_lifespan: 直接更新寿命（调用方负责提交事务）
- batch_decrement_lifespan: 批量将指定用户寿命 -1（不小于 0）
"""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.user_life import UserLife


async def get_by_id(db: AsyncSession, user_id: int) -> UserLife:
    """按主键查询用户；不存在时抛 NotFoundError(40401)。"""
    user = await db.get(UserLife, user_id)
    if user is None:
        raise NotFoundError("用户不存在")
    return user


async def get_active_users(db: AsyncSession) -> list[UserLife]:
    """查询所有 status=1 且 lifespan>0 的活跃用户。"""
    result = await db.execute(
        select(UserLife).where(UserLife.status == 1, UserLife.lifespan > 0)
    )
    return list(result.scalars().all())


async def update_lifespan(db: AsyncSession, user_id: int, new_lifespan: int) -> UserLife:
    """更新指定用户的寿命（调用方负责提交事务）。"""
    user = await get_by_id(db, user_id)
    user.lifespan = new_lifespan
    return user


async def batch_decrement_lifespan(db: AsyncSession, user_ids: list[int]) -> list[UserLife]:
    """批量将指定用户寿命 -1（不小于 0）；返回被更新的用户对象列表。"""
    if not user_ids:
        return []
    result = await db.execute(select(UserLife).where(UserLife.id.in_(user_ids)))
    users = list(result.scalars().all())
    for user in users:
        user.lifespan = max(0, user.lifespan - 1)
    return users


async def list_users(
    db: AsyncSession,
    status: int | None = None,
    identity_type: int | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[UserLife], int]:
    """分页列出用户，支持按 status / identity_type 筛选，按 id 升序。

    返回 (用户列表, 总数)。
    """
    stmt = select(UserLife)
    count_stmt = select(func.count()).select_from(UserLife)
    if status is not None:
        stmt = stmt.where(UserLife.status == status)
        count_stmt = count_stmt.where(UserLife.status == status)
    if identity_type is not None:
        stmt = stmt.where(UserLife.identity_type == identity_type)
        count_stmt = count_stmt.where(UserLife.identity_type == identity_type)

    offset = max(0, (page - 1) * page_size)
    stmt = stmt.order_by(UserLife.id.asc()).limit(page_size).offset(offset)
    users = list((await db.execute(stmt)).scalars().all())
    total = (await db.execute(count_stmt)).scalar() or 0
    return users, total
