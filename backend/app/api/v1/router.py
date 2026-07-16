"""v1 API 路由聚合器。

各业务模块（auth / user_life / ghost / admin ...）在此通过
`api_router.include_router(...)` 挂载，统一带前缀 /api/v1。
"""

from fastapi import APIRouter

api_router = APIRouter()


@api_router.get("/health")
async def health() -> dict:
    """v1 健康检查。"""
    return {"status": "ok"}
