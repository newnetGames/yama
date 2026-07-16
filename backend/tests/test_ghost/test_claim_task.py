"""小鬼领取勾魂任务集成测试。

覆盖：
- test_claim_success：正常领取
- test_claim_already_claimed：领取已被领取的任务返回 40901
- test_claim_concurrent：模拟并发领取（asyncio.gather），只有一个成功
"""

import asyncio

from sqlalchemy import select, text

from app.core.security import create_access_token, hash_password
from app.models.ghost import Ghost
from app.models.soul_harvest_task import SoulHarvestTask
from app.models.user_life import UserLife
from app.services.task_service import claim_task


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


async def test_claim_success(client, db_session):
    ghost = await _make_ghost(db_session, "claimok")
    user = await _make_user(db_session, "claimuser")
    task = await _make_task(db_session, user.id)

    token = _ghost_token(ghost.id)
    resp = await client.post(
        f"/api/v1/ghost/tasks/{task.id}/claim",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["status"] == "claimed"

    # 任务行已更新为 claimed 且绑定小鬼
    await db_session.refresh(task)
    assert task.status == "claimed"
    assert task.ghost_id == ghost.id


async def test_claim_already_claimed(client, db_session):
    g1 = await _make_ghost(db_session, "claimg1")
    g2 = await _make_ghost(db_session, "claimg2")
    user = await _make_user(db_session, "claimuser2")
    task = await _make_task(db_session, user.id)

    # g1 领取成功
    r1 = await client.post(
        f"/api/v1/ghost/tasks/{task.id}/claim",
        headers={"Authorization": f"Bearer {_ghost_token(g1.id)}"},
    )
    assert r1.json()["code"] == 0

    # g2 再领取同一任务 -> 冲突 40901
    r2 = await client.post(
        f"/api/v1/ghost/tasks/{task.id}/claim",
        headers={"Authorization": f"Bearer {_ghost_token(g2.id)}"},
    )
    assert r2.json()["code"] == 40901


async def test_claim_concurrent(client, db_session, session_factory):
    """两个小鬼并发领取同一任务，行锁保证只有一个成功。"""
    # 准备数据：独立提交，确保并发会话可见
    ghost_a = Ghost(
        ghost_name="conc_a", password_hash=hash_password("x"), total_merit=0, level=1, status=1
    )
    ghost_b = Ghost(
        ghost_name="conc_b", password_hash=hash_password("x"), total_merit=0, level=1, status=1
    )
    user = UserLife(
        username="conc_user",
        password_hash=hash_password("x"),
        identity_type=1,
        lifespan=10,
        merit=0,
        status=1,
    )
    async with session_factory() as s:
        s.add_all([ghost_a, ghost_b, user])
        await s.commit()
        await s.refresh(ghost_a)
        await s.refresh(ghost_b)
        await s.refresh(user)
        task = SoulHarvestTask(user_id=user.id, status="pending", merit_reward=10)
        s.add(task)
        await s.commit()
        await s.refresh(task)
        task_id = task.id
        gid_a, gid_b, uid = ghost_a.id, ghost_b.id, user.id

    async def _claim(gid: int):
        async with session_factory() as s:
            try:
                await claim_task(s, task_id, gid)
                return "ok"
            except Exception:
                return "err"

    results = await asyncio.gather(_claim(gid_a), _claim(gid_b))
    assert results.count("ok") == 1
    assert results.count("err") == 1

    # 清理：删除本次提交的数据，保持测试库干净
    async with session_factory() as s:
        await s.execute(
            text("DELETE FROM soul_harvest_task WHERE id = :id"), {"id": task_id}
        )
        await s.execute(text("DELETE FROM user_life WHERE id = :id"), {"id": uid})
        await s.execute(
            text("DELETE FROM ghost WHERE id IN :ids"), {"ids": (gid_a, gid_b)}
        )
        await s.commit()
