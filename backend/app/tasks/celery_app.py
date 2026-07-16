"""Celery 实例配置 + Beat 调度表。

- Broker / Result 后端均使用 Redis（见 settings.CELERY_BROKER_URL = redis://localhost:6379/1）
- Beat 每日 00:00 触发 lifespan_decay 任务
- 配置 task_routes（队列路由）与 task_time_limit（执行超时）
"""

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "yama",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_BROKER_URL,
    include=["app.tasks.lifespan_task", "app.tasks.task_generator"],
)

celery_app.conf.update(
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    # 可靠性配置
    task_acks_late=True,  # 任务完成后才 ACK（防止 Worker 崩溃丢失任务）
    task_reject_on_worker_lost=True,  # Worker 丢失时拒绝任务（重新入队）
    worker_prefetch_multiplier=1,  # 每次只预取 1 个任务
    task_time_limit=1800,  # 单任务硬超时 30 分钟
    # 队列路由
    task_routes={
        "lifespan_decay": {"queue": "lifespan"},
        "app.tasks.task_generator.generate_harvest_task": {"queue": "tasks"},
    },
    # Beat 定时调度表：每日 00:00 执行寿命衰减
    beat_schedule={
        "lifespan-daily-decay": {
            "task": "lifespan_decay",
            "schedule": crontab(hour=0, minute=0),
        },
    },
)
