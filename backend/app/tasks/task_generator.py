"""寿命归零 → 生成勾魂任务（脚手架占位）。"""

from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.task_generator.generate_harvest_task")
def generate_harvest_task() -> str:
    """对 lifespan=0 的用户生成 soul_harvest_task。

    TODO: 在 Service / Repository 层实现具体业务逻辑与事务。
    """
    return "generate_harvest_task executed"
