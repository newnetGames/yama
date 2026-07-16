"""FastAPI 应用入口。

挂载路由 / 中间件 / 全局异常处理。核心基础设施（config / database / redis /
security / exceptions）与 v1 路由聚合器（/api/v1）在此装配。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.admin import admin_router
from app.api.v1.ghost import ghost_router
from app.api.v1.life import life_router
from app.api.v1.router import api_router
from app.core.exception_handlers import register_exception_handlers

app = FastAPI(
    title="阎王生死簿管理系统",
    description="人生 / 小鬼 / 后管三端统一后端 API",
    version="0.1.0",
)

# CORS 中间件：开发期放开，生产应收紧 allow_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局异常处理器：统一返回 {code, message, data, timestamp}
register_exception_handlers(app)

# 业务路由统一挂载在 /api/v1 前缀下
app.include_router(api_router, prefix="/api/v1")

# 三端认证路由，分别挂载在 /api/v1/{life,ghost,admin}
app.include_router(life_router, prefix="/api/v1/life")
app.include_router(ghost_router, prefix="/api/v1/ghost")
app.include_router(admin_router, prefix="/api/v1/admin")


@app.get("/health")
async def health() -> dict:
    """根健康检查接口。"""
    return {"status": "ok"}
