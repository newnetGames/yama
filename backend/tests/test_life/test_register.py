"""人生用户注册集成测试。

覆盖：
- test_register_success：注册成功，返回身份与寿命
- test_register_duplicate_username：重复用户名返回 40901
- test_register_invalid_password：短密码返回 40001
"""

import pytest

from app.core.security import hash_password
from app.models.identity_config import IdentityConfig

# 与 scripts/init_db.py 一致的 4 类身份配置（仅测试所需字段）
_IDENTITY_ROWS = [
    (1, 1, 100, 35, "人类"),
    (2, 1, 10000, 15, "动物"),
    (3, 1, 100000, 10, "植物"),
    (4, 1, 10, 40, "微生物"),
]


async def _seed_identity(db_session) -> None:
    """写入身份配置（register 依赖 identity_config 做加权随机）。"""
    for type_, lo, hi, weight, desc in _IDENTITY_ROWS:
        db_session.add(
            IdentityConfig(
                identity_type=type_,
                lifespan_min=lo,
                lifespan_max=hi,
                probability_weight=weight,
                description=desc,
            )
        )
    await db_session.commit()


@pytest.fixture
async def identity_seeded(db_session):
    await _seed_identity(db_session)
    yield


async def test_register_success(client, identity_seeded):
    resp = await client.post(
        "/api/v1/life/register",
        json={"username": "lifeuser1", "password": "secret123"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    data = body["data"]
    assert data["username"] == "lifeuser1"
    assert data["identity_type"] in (1, 2, 3, 4)
    assert data["identity_name"]
    assert data["lifespan"] > 0
    assert data["merit"] == 0


async def test_register_duplicate_username(client, identity_seeded):
    r1 = await client.post(
        "/api/v1/life/register",
        json={"username": "dupuser", "password": "secret123"},
    )
    assert r1.status_code == 200
    assert r1.json()["code"] == 0

    r2 = await client.post(
        "/api/v1/life/register",
        json={"username": "dupuser", "password": "secret123"},
    )
    assert r2.json()["code"] == 40901


async def test_register_invalid_password(client, identity_seeded):
    r = await client.post(
        "/api/v1/life/register",
        json={"username": "badpw", "password": "123"},
    )
    assert r.json()["code"] == 40001
