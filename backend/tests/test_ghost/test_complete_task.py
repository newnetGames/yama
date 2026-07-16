"""小鬼完成任务集成测试。

覆盖：
- test_complete_success：完成后功德增加 + 日志写入 + 用户死亡
- test_complete_not_claimed：完成非 claimed 状态任务返回错误
- test_complete_wrong_ghost：其他小鬼尝试完成返回错误
"""

from sqlalchemy import select

from app.core.security import create_access_token, hash_password
from app.models.ghost import Ghost
from app.models.merit_log import MeritLog
from app.models.soul_harvest_task import SoulHarvestTask
from app.models.user_life import UserLife


def _ghost_token(ghost_id: int) -> str:
    return create_access_token(ghost_id, "ghost", "ghost")


async def _make_ghost(db_session, name: str) -> Ghost:
    ghost = Ghost(
        ghost_name=name,
        password_hash=hash_password("ghost123"),
        total_merit=0,
        level=1,
        status=1,
    )
    db_session.add(ghost)
    await db_session.commit()
    await db_session.refresh(ghost)
    return ghost


async def _make_user(db_session, username: str) -> UserLife:
    user = UserLife(
        username=username,
        password_hash=hash_password("user123"),
        identity_type=1,
        lifespan=10,
        merit=0,
        status=1,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def _make_task(db_session, user_id: int) -> SoulHarvestTask:
    task = SoulHarvestTask(user_id=user_id, status="pending", merit_reward=10)
    db_session.add(task)
    await db_session.commit()
    await db_session.refresh(task)
    return task


async def test_complete_success(client, db_session):
    ghost = await _make_ghost(db_session, "compl_ok")
    user = await _make_user(db_session, "compl_user")
    task = await _make_task(db_session, user.id)
    token = _ghost_token(ghost.id)

    # 先领取
    r1 = await client.post(
        f"/api/v1/ghost/tasks/{task.id}/claim",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r1.json()["code"] == 0

    # 再完成
    r2 = await client.post(
        f"/api/v1/ghost/tasks/{task.id}/complete",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r2.json()["code"] == 0

    # 功德增加
    await db_session.refresh(ghost)
    assert ghost.total_merit == task.merit_reward

    # 功德日志写入
    log = (
        await db_session.execute(
            select(MeritLog).where(
                MeritLog.target_id == ghost.id,
                MeritLog.change_type == "task_complete",
            )
        )
    ).scalar_one_or_none()
    assert log is not None
    assert log.change_amount == task.merit_reward

    # 目标用户死亡
    await db_session.refresh(user)
    assert user.status == 3


async def test_complete_not_claimed(client, db_session):
    ghost = await _make_ghost(db_session, "compl_nc")
    user = await _make_user(db_session, "compl_user_nc")
    task = await _make_task(db_session, user.id)  # 仍为 pending
    token = _ghost_token(ghost.id)

    r = await client.post(
        f"/api/v1/ghost/tasks/{task.id}/complete",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.json()["code"] == 40901


async def test_complete_wrong_ghost(client, db_session):
    g1 = await _make_ghost(db_session, "compl_g1")
    g2 = await _make_ghost(db_session, "compl_g2")
    user = await _make_user(db_session, "compl_user_wg")
    task = await _make_task(db_session, user.id)
    token_g1 = _ghost_token(g1.id)
    token_g2 = _ghost_token(g2.id)

    # g1 领取
    r1 = await client.post(
        f"/api/v1/ghost/tasks/{task.id}/claim",
        headers={"Authorization": f"Bearer {token_g1}"},
    )
    assert r1.json()["code"] == 0

    # g2 完成 -> 归属错误，返回 40901
    r2 = await client.post(
        f"/api/v1/ghost/tasks/{task.id}/complete",
        headers={"Authorization": f"Bearer {token_g2}"},
    )
    assert r2.json()["code"] == 40901
