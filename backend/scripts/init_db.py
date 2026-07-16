"""初始化数据库：创建库 + 运行 Alembic 迁移 + 写入种子数据。

用法（在 backend 目录下）：
    python scripts/init_db.py

依赖环境变量（docker-compose 已注入，本地可参考 .env.example）：
    MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE, DATABASE_URL
"""

import asyncio
import os
import subprocess
import sys

import bcrypt
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

# 将 backend 目录加入 sys.path，便于导入 app 包
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BACKEND_DIR)

from app.models import AdminUser, Ghost, IdentityConfig  # noqa: E402


def hash_password(password: str) -> str:
    """使用 bcrypt 生成密码哈希（兼容 bcrypt>=4.1 / 5.x）。

    注：passlib 1.7.x 与 bcrypt>=4.1 的 backend 探测不兼容，故直接调用 bcrypt。
    生成的 $2b$ 哈希与 passlib 格式一致，可被标准 bcrypt 校验。
    """
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def get_env(name: str, default: str) -> str:
    return os.getenv(name, default)


async def create_database() -> None:
    host = get_env("MYSQL_HOST", "mysql")
    port = get_env("MYSQL_PORT", "3306")
    user = get_env("MYSQL_USER", "root")
    password = get_env("MYSQL_PASSWORD", "yama123")
    database = get_env("MYSQL_DATABASE", "yama_db")

    url = f"mysql+aiomysql://{user}:{password}@{host}:{port}/"
    engine = create_async_engine(url, echo=False)
    async with engine.connect() as conn:
        await conn.execute(
            text(
                f"CREATE DATABASE IF NOT EXISTS `{database}` "
                "DEFAULT CHARACTER SET utf8mb4 DEFAULT COLLATE utf8mb4_unicode_ci"
            )
        )
        await conn.commit()
    await engine.dispose()
    print(f"[init_db] 数据库 {database} 已就绪")


def run_migrations() -> None:
    database_url = get_env(
        "DATABASE_URL", "mysql+aiomysql://root:yama123@mysql:3306/yama_db"
    )
    env = dict(os.environ)
    env["DATABASE_URL"] = database_url
    print("[init_db] 运行 Alembic 迁移 ...")
    subprocess.run(["alembic", "upgrade", "head"], cwd=BACKEND_DIR, env=env, check=True)


async def seed() -> None:
    database_url = get_env(
        "DATABASE_URL", "mysql+aiomysql://root:yama123@mysql:3306/yama_db"
    )
    engine = create_async_engine(database_url, echo=False)
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async with session_factory() as session:
        # 1. identity_config 4 行
        count = (await session.execute(text("SELECT COUNT(*) FROM identity_config"))).scalar()
        if count == 0:
            session.add_all(
                [
                    IdentityConfig(
                        identity_type=1,
                        lifespan_min=1,
                        lifespan_max=100,
                        probability_weight=35,
                        description="人类 — 标准寿命，寿命范围 1-100",
                    ),
                    IdentityConfig(
                        identity_type=2,
                        lifespan_min=1,
                        lifespan_max=10000,
                        probability_weight=15,
                        description="动物 — 长寿可能，寿命范围 1-10000",
                    ),
                    IdentityConfig(
                        identity_type=3,
                        lifespan_min=1,
                        lifespan_max=100000,
                        probability_weight=10,
                        description="植物 — 极长寿命，寿命范围 1-100000",
                    ),
                    IdentityConfig(
                        identity_type=4,
                        lifespan_min=1,
                        lifespan_max=10,
                        probability_weight=40,
                        description="微生物 — 极短寿命，寿命范围 1-10",
                    ),
                ]
            )
            await session.commit()
            print("[init_db] 写入 identity_config 4 行")

        # 2. 默认阎王账号（密码 admin123）
        count = (
            await session.execute(text("SELECT COUNT(*) FROM admin_user WHERE username='yama'"))
        ).scalar()
        if count == 0:
            session.add(
                AdminUser(
                    username="yama",
                    password_hash=hash_password("admin123"),
                    role="yama",
                    status=1,
                )
            )
            await session.commit()
            print("[init_db] 创建阎王账号 yama / admin123")

        # 3. 测试小鬼（密码 ghost123）
        count = (
            await session.execute(
                text("SELECT COUNT(*) FROM ghost WHERE ghost_name IN ('小鬼甲','小鬼乙')")
            )
        ).scalar()
        if count == 0:
            session.add_all(
                [
                    Ghost(
                        ghost_name="小鬼甲",
                        password_hash=hash_password("ghost123"),
                        total_merit=0,
                        level=1,
                        status=1,
                    ),
                    Ghost(
                        ghost_name="小鬼乙",
                        password_hash=hash_password("ghost123"),
                        total_merit=50,
                        level=2,
                        status=1,
                    ),
                ]
            )
            await session.commit()
            print("[init_db] 创建测试小鬼 小鬼甲 / 小鬼乙 (ghost123)")

    await engine.dispose()


async def main() -> None:
    await create_database()
    run_migrations()
    await seed()
    print("[init_db] 初始化完成")


if __name__ == "__main__":
    asyncio.run(main())
