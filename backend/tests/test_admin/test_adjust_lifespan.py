"""后管调整寿命集成测试。

覆盖：
- test_yama_adjust：阎王增减寿命成功
- test_judge_adjust：判官尝试调整返回 40301
- test_adjust_to_zero：寿命调为 0 后生成勾魂任务
"""

from sqlalchemy import select

from app.core.security import create_access_token, hash_password
from app.models.soul_harvest_task import SoulHarvestTask
from app.models.user_life import UserLife


def _yama_token() -> str:
    return create_access_token(1, "admin", "yama")


def _judge_token() -> str:
    return create_access_token(2, "admin", "judge")


async def _make_user(db_session, lifespan: int) -> UserLife:
    user = UserLife(
        username="admin_user",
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


async def test_yama_adjust(client, db_session):
    user = await _make_user(db_session, lifespan=10)
    token = _yama_token()

    resp = await client.put(
        f"/api/v1/admin/users/{user.id}/lifespan",
        json={"delta": -3, "reason": "测试扣减"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["code"] == 0

    await db_session.refresh(user)
    assert user.lifespan == 7


async def test_judge_adjust(client, db_session):
    user = await _make_user(db_session, lifespan=10)
    token = _judge_token()

    resp = await client.put(
        f"/api/v1/admin/users/{user.id}/lifespan",
        json={"delta": -3, "reason": "判官尝试"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.json()["code"] == 40301

    # 寿命未被改动
    await db_session.refresh(user)
    assert user.lifespan == 10


async def test_adjust_to_zero(client, db_session):
    user = await _make_user(db_session, lifespan=10)
    token = _yama_token()

    resp = await client.put(
        f"/api/v1/admin/users/{user.id}/lifespan",
        json={"delta": -10, "reason": "归零"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.json()["code"] == 0

    await db_session.refresh(user)
    assert user.lifespan == 0
    # 寿命归零 -> 用户状态置为待勾魂(2)
    assert user.status == 2

    # 生成 pending 勾魂任务
    task = (
        await db_session.execute(
            select(SoulHarvestTask).where(
                SoulHarvestTask.user_id == user.id,
                SoulHarvestTask.status == "pending",
            )
        )
    ).scalar_one_or_none()
    assert task is not None
