"""寿命每日衰减任务（Celery）。

三层幂等防护：
  第一层：Celery task_id 去重（框架内建）
  第二层：Redis 分布式锁 SET lifespan:decay:{date} NX EX 3600，
          同一天只允许一个 Worker 执行；获取失败则跳过
  第三层：lifespan_log 唯一索引 (user_id, change_type, DATE(created_at)) 兜底，
          由 daily_decay 内部检查今日是否已有衰减记录

执行流程：获取分布式锁 -> 调用 lifespan_service.daily_decay(db) -> 记录日志 -> 释放锁。
"""

import asyncio
import logging
from datetime import date

from celery import Task
from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.database import AsyncSessionLocal
from app.services.lifespan_service import daily_decay
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)

LOCK_TTL_SECONDS = 3600


@celery_app.task(
    name="lifespan_decay",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    acks_late=True,
    reject_on_worker_lost=True,
)
def lifespan_decay_task(self: Task) -> dict:
    """每日寿命衰减定时任务。"""
    target_date = date.today().isoformat()
    lock_key = f"lifespan:decay:{target_date}"

    async def _run() -> dict:
        # 每次执行新建 Redis 客户端，绑定到当前事件循环，避免跨 loop 复用连接
        redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        try:
            # 第二层：Redis 分布式锁
            try:
                acquired = await redis_client.set(
                    lock_key, "locked", nx=True, ex=LOCK_TTL_SECONDS
                )
            except RedisError as exc:
                logger.error("寿命衰减任务获取 Redis 锁失败: %s, error=%s", target_date, exc)
                raise self.retry(exc=exc, countdown=60, max_retries=3)

            if not acquired:
                logger.info("寿命衰减任务已执行过，跳过: %s", target_date)
                return {"status": "skipped", "reason": "already_executed"}

            try:
                async with AsyncSessionLocal() as db:
                    result = await daily_decay(db)
                logger.info("寿命衰减任务完成: %s, 结果=%s", target_date, result)
                return result
            except Exception as exc:  # noqa: BLE001
                logger.error("寿命衰减任务失败: %s, error=%s", target_date, exc)
                # 任务失败删除锁，允许重试
                try:
                    await redis_client.delete(lock_key)
                except RedisError:
                    pass
                raise self.retry(exc=exc, countdown=60, max_retries=3)
        finally:
            await redis_client.aclose()

    return asyncio.run(_run())
