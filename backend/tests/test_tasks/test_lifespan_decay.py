"""每日寿命衰减定时任务集成测试（直接调用 daily_decay 服务）。

覆盖：
- test_daily_decay：衰减后寿命减 1 + 日志写入
- test_idempotent：重复执行不重复扣减
- test_zero_generates_task：寿命归零生成勾魂任务
"""

from sqlalchemy import select

from app.core.security import hash_password
from app.models.lifespan_log import LifespanLog
from app.models.soul_harvest_task import SoulHarvestTask
from app.models.user_life import UserLife
from app.services.lifespan_service import daily_decay


async def _make_user(db_session, lifespan: int) -> UserLife:
    user = UserLife(
        username="decay_user",
        password_hash=hash_password("user123"),
        identity_type=1,
        lifespan=lifespan,
        merit=0,
        status=1,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def test_daily_decay(db_session):
    user = await _make_user(db_session, lifespan=5)

    result = await daily_decay(db_session)
    assert result["status"] == "success"
    assert result["decayed_count"] >= 1

    await db_session.refresh(user)
    assert user.lifespan == 4

    log = (
        await db_session.execute(
            select(LifespanLog).where(
                LifespanLog.user_id == user.id,
                LifespanLog.change_type == "daily_decay",
            )
        )
    ).scalar_one_or_none()
    assert log is not None
    assert log.change_amount == -1
    assert log.lifespan_after == 4


async def test_idempotent(db_session):
    user = await _make_user(db_session, lifespan=5)

    r1 = await daily_decay(db_session)
    assert r1["decayed_count"] >= 1

    r2 = await daily_decay(db_session)
    assert r2["status"] == "skipped"
    assert r2["decayed_count"] == 0

    # 仅衰减一次
    await db_session.refresh(user)
    assert user.lifespan == 4


async def test_zero_generates_task(db_session):
    user = await _make_user(db_session, lifespan=1)

    result = await daily_decay(db_session)
    assert result["zero_lifespan_count"] >= 1

    await db_session.refresh(user)
    assert user.lifespan == 0
    # 寿命归零 -> 用户状态置为待勾魂(2)
    assert user.status == 2

    task = (
        await db_session.execute(
            select(SoulHarvestTask).where(
                SoulHarvestTask.user_id == user.id,
                SoulHarvestTask.status == "pending",
            )
        )
    ).scalar_one_or_none()
    assert task is not None
