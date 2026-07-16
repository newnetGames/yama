"""pytest 公共 fixtures：测试数据库、async 会话、FastAPI 异步客户端。

设计要点：
- 测试库 yama_test_db 在 session 级创建并建表（基于 app.models.Base.metadata）
- 每个测试用例通过「事务 + 嵌套 savepoint」实现回滚隔离：
  * 单个连接开启事务，session 在其上 begin_nested()
  * 应用代码中的 db.commit() 仅提交 savepoint（由 after_transaction_end 监听器重启）
  * 测试结束后 connection.rollback() 回滚整个外层事务，数据彻底清除
- client fixture 将 get_db 依赖覆盖为同一测试会话，使 HTTP 请求与测试准备共享事务
- 并发测试（test_claim_concurrent）使用独立连接（session_factory）以触发真实行锁竞争
"""

import os
import sys

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

# 将 backend 目录加入 sys.path，确保 `import app` 可用
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app.core.database import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "mysql+aiomysql://root:yama123@localhost:3306/yama_test_db",
)
TEST_DB_NAME = TEST_DATABASE_URL.rsplit("/", 1)[-1].split("?")[0]


@pytest_asyncio.fixture(scope="session")
async def engine():
    """创建测试库并建表，返回测试引擎（session 级复用）。"""
    # 1. 连接 MySQL 服务根，创建测试库（若不存在）
    root_url = TEST_DATABASE_URL.rsplit("/", 1)[0] + "/"
    root_engine = create_async_engine(root_url, echo=False)
    async with root_engine.connect() as conn:
        await conn.execute(
            text(
                f"CREATE DATABASE IF NOT EXISTS `{TEST_DB_NAME}` "
                "DEFAULT CHARACTER SET utf8mb4 DEFAULT COLLATE utf8mb4_unicode_ci"
            )
        )
        await conn.commit()
    await root_engine.dispose()

    # 2. 连接测试库，重建表结构
    engine = create_async_engine(TEST_DATABASE_URL, echo=False, pool_pre_ping=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(engine):
    """函数级 async 会话：基于单连接事务 + savepoint，测试后整体回滚。"""
    connection = await engine.connect()
    await connection.begin()
    session = AsyncSession(bind=connection, expire_on_commit=False)

    # 开启嵌套事务（savepoint），使应用层 db.commit() 仅提交 savepoint
    await session.begin_nested()

    # 每次 savepoint 提交后重启一个新的 savepoint，保证后续提交/查询可用
    @event.listens_for(session.sync_session, "after_transaction_end")
    def restart_savepoint(sess, transaction):
        if transaction.nested and not transaction._parent.nested:
            sess.expire_all()
            sess.begin_nested()

    try:
        yield session
    finally:
        await session.close()
        await connection.rollback()
        await connection.close()


@pytest_asyncio.fixture
async def client(db_session):
    """FastAPI 异步测试客户端（httpx.AsyncClient + ASGITransport）。

    get_db 被覆盖为与测试准备共享的同一 db_session，所有请求均在测试事务内。
    """
    app.dependency_overrides[get_db] = lambda: db_session

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def session_factory(engine):
    """独立会话工厂：用于需要真实并发（多连接行锁）的场景。"""
    return async_sessionmaker(bind=engine, expire_on_commit=False, class_=AsyncSession)
