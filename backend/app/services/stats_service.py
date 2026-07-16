"""后管数据看板统计服务。

汇总总用户数、活跃用户数、待领取任务数、小鬼总数，以及身份类型分布与
近 14 天每日注册趋势。统计查询均为只读聚合，不修改任何业务数据。
"""

from collections import Counter
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ghost import Ghost
from app.models.soul_harvest_task import SoulHarvestTask
from app.models.user_life import UserLife

_IDENTITY_MAP: dict[int, str] = {1: "人类", 2: "动物", 3: "植物", 4: "微生物"}


async def get_dashboard_stats(db: AsyncSession) -> dict[str, Any]:
    """计算后管数据看板所需的全部统计指标。"""
    total_users = await db.scalar(select(func.count()).select_from(UserLife)) or 0
    active_users = (
        await db.scalar(
            select(func.count()).select_from(UserLife).where(UserLife.status == 1)
        )
        or 0
    )
    pending_tasks = (
        await db.scalar(
            select(func.count())
            .select_from(SoulHarvestTask)
            .where(SoulHarvestTask.status == "pending")
        )
        or 0
    )
    ghost_count = await db.scalar(select(func.count()).select_from(Ghost)) or 0

    id_rows = (
        await db.execute(
            select(UserLife.identity_type, func.count()).group_by(
                UserLife.identity_type
            )
        )
    ).all()
    identity_distribution = [
        {
            "identity_type": identity_type,
            "identity_name": _IDENTITY_MAP.get(identity_type, "未知"),
            "count": count,
        }
        for identity_type, count in id_rows
    ]

    # 近 14 天每日注册趋势（按注册日期聚合）
    cutoff = datetime.now() - timedelta(days=13)
    date_rows = (
        await db.execute(
            select(UserLife.created_at).where(UserLife.created_at >= cutoff)
        )
    ).all()
    daily_counter: Counter[str] = Counter()
    for (created_at,) in date_rows:
        if created_at is None:
            continue
        daily_counter[created_at.strftime("%Y-%m-%d")] += 1

    daily_registrations = [
        {
            "date": (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d"),
            "count": daily_counter.get(
                (datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d"), 0
            ),
        }
        for i in range(13, -1, -1)
    ]

    return {
        "total_users": total_users,
        "active_users": active_users,
        "pending_tasks": pending_tasks,
        "ghost_count": ghost_count,
        "identity_distribution": identity_distribution,
        "daily_registrations": daily_registrations,
    }
