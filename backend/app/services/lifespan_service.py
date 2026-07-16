"""寿命系统服务层。

- get_lifespan: 查询当前用户寿命与身份信息
- adjust_lifespan: 管理员手动调整寿命（行锁 + 事务 + 日志 + 归零触发勾魂）
- daily_decay: 每日批量衰减（分批 1000 / 事务 / 日志 / 归零触发勾魂 / 幂等兜底）

说明：
- 所有寿命变更均写入 lifespan_log，change_type 取 'manual_adjust' / 'daily_decay'
- lifespan_log 上对 (user_id, change_type, decay_date) 建有唯一索引（仅 daily_decay 填 decay_date），
  作为每日衰减的第三层幂等兜底
- 寿命归零时调用 task_service 生成勾魂任务（占位），并将用户状态置为 2（待勾魂）
"""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.lifespan_log import LifespanLog
from app.models.user_life import UserLife
from app.repositories.user_life_repo import get_by_id
from app.services.identity_service import get_identity_name_map
from app.services.task_service import generate_soul_task

# 每日衰减分批大小
DECAY_BATCH_SIZE = 1000


async def get_lifespan(db: AsyncSession, user_id: int) -> dict:
    """查询用户寿命及身份信息。

    返回 {lifespan, identity_type, identity_name}。
    """
    user = await get_by_id(db, user_id)
    identity_map = await get_identity_name_map(db)
    return {
        "lifespan": user.lifespan,
        "identity_type": user.identity_type,
        "identity_name": identity_map.get(user.identity_type, f"未知({user.identity_type})"),
    }


async def adjust_lifespan(
    db: AsyncSession,
    user_id: int,
    delta: int,
    operator_id: int,
    reason: str,
) -> dict:
    """管理员手动调整寿命，整段在同一事务内完成。

    流程：
      1. SELECT ... FOR UPDATE 行锁用户
      2. lifespan_after = max(0, lifespan_before + delta)
      3. 更新 user_life.lifespan
      4. 写入 lifespan_log（change_type='manual_adjust'）
      5. 若归零，调用 task_service 生成勾魂任务 + 状态置 2
      6. 提交事务
    """
    result = await db.execute(
        select(UserLife).where(UserLife.id == user_id).with_for_update()
    )
    user = result.scalar_one_or_none()
    if user is None:
        raise NotFoundError("用户不存在")

    lifespan_before = user.lifespan
    lifespan_after = max(0, lifespan_before + delta)
    change_amount = lifespan_after - lifespan_before

    user.lifespan = lifespan_after
    db.add(
        LifespanLog(
            user_id=user_id,
            change_type="manual_adjust",
            change_amount=change_amount,
            lifespan_before=lifespan_before,
            lifespan_after=lifespan_after,
            decay_date=None,
            operator_id=operator_id,
            reason=reason or "",
        )
    )

    if lifespan_after == 0:
        await generate_soul_task(db, user_id)

    await db.commit()
    return {
        "user_id": user_id,
        "lifespan_before": lifespan_before,
        "lifespan_after": lifespan_after,
        "change_amount": change_amount,
    }


async def daily_decay(db: AsyncSession) -> dict:
    """每日寿命衰减：对所有 status=1 且 lifespan>0 的用户执行 -1。

    幂等设计（第三层）：若今日已存在 daily_decay 日志则直接跳过，避免重复扣减。
    分批处理（每批 1000），每批在独立事务内提交；归零用户生成勾魂任务。

    返回 {status, decayed_count, zero_lifespan_count}。
    """
    today = date.today()

    # 第三层幂等兜底：今日已衰减过则跳过
    already = await db.scalar(
        select(func.count())
        .select_from(LifespanLog)
        .where(
            LifespanLog.change_type == "daily_decay",
            func.date(LifespanLog.created_at) == today,
        )
    )
    if already and already > 0:
        return {
            "status": "skipped",
            "reason": "already_executed",
            "decayed_count": 0,
            "zero_lifespan_count": 0,
        }

    decayed_count = 0
    zero_lifespan_count = 0
    offset = 0

    while True:
        users = (
            await db.scalars(
                select(UserLife)
                .where(UserLife.status == 1, UserLife.lifespan > 0)
                .order_by(UserLife.id)
                .limit(DECAY_BATCH_SIZE)
                .offset(offset)
            )
        ).all()
        if not users:
            break

        for user in users:
            lifespan_before = user.lifespan
            lifespan_after = lifespan_before - 1
            user.lifespan = lifespan_after
            db.add(
                LifespanLog(
                    user_id=user.id,
                    change_type="daily_decay",
                    change_amount=-1,
                    lifespan_before=lifespan_before,
                    lifespan_after=lifespan_after,
                    decay_date=today,
                    operator_id=None,
                    reason=f"daily_decay_{today.isoformat()}",
                )
            )
            decayed_count += 1
            if lifespan_after == 0:
                await generate_soul_task(db, user.id)
                zero_lifespan_count += 1

        await db.commit()
        offset += DECAY_BATCH_SIZE

    return {
        "status": "success",
        "decayed_count": decayed_count,
        "zero_lifespan_count": zero_lifespan_count,
    }
