"""Redis 异步连接池。"""

from redis.asyncio import ConnectionPool, Redis

from app.core.config import settings

_pool = ConnectionPool.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    max_connections=50,
)

redis_client: Redis = Redis(connection_pool=_pool)


async def get_redis() -> Redis:
    """FastAPI 依赖：返回共享的异步 Redis 客户端。"""
    return redis_client
