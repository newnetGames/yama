# ADR-002: 定时任务方案

> **状态**: 已决定  
> **日期**: 2026-07-10  
> **决策者**: 程基岩（engineering-lead）

---

## 上下文

阎王生死簿系统的核心业务规则之一是"寿命每天减一"。当用户寿命归零时，系统需自动生成勾魂任务。这需要一个可靠的定时任务机制。

### 业务需求

1. **每日寿命衰减**：每天凌晨 00:00 执行，将所有活跃用户的寿命减 1
2. **勾魂任务生成**：寿命归零的用户，自动生成一条 `soul_harvest_task`（status=pending）
3. **幂等性**：任务可能因故障重试，不能重复扣减寿命
4. **可观测性**：需记录任务执行结果、耗时、异常

### 技术约束

1. 后端已选 FastAPI（见 ADR-001），需选择与之兼容的定时任务方案
2. 用户注重数据一致性，定时任务必须在事务内完成
3. 生产环境可能部署多实例（水平扩展），需防止重复执行
4. 用户熟悉 Redis（Java 技术栈背景），可利用 Redis 做分布式锁

### 候选方案

| 方案 | 组件 | 核心特征 |
|------|------|---------|
| A | Celery + Celery Beat + Redis | 分布式任务队列，成熟稳定，支持定时调度 |
| B | APScheduler | 轻量级进程内调度器，无需额外组件 |
| C | FastAPI BackgroundTasks + 外部触发 | 最轻量，依赖外部 cron 调用 API |

---

## 决策

**选择方案 A：Celery + Celery Beat + Redis**

- **Celery 5.4+**：任务执行引擎
- **Celery Beat**：定时调度器（crontab 风格配置）
- **Redis 7.x**：消息代理（Broker）+ 结果后端（Result Backend）+ 分布式锁

---

## 理由

### 1. 分布式安全 — 防止多实例重复执行

生产环境可能部署多个 API 实例。如果使用 APScheduler（进程内调度），每个实例都会触发定时任务，导致寿命被多次扣减。

Celery Beat 是单实例运行的调度器（只有一个 Beat 进程），从架构层面避免重复触发。即使 Beat 宕机重启，Celery 的任务去重机制 + 我们的 Redis 分布式锁 + 数据库幂等设计，可以三重保障不重复执行。

```
┌─────────────┐     ┌───────────────┐     ┌─────────────────┐
│ Celery Beat │────►│ Redis Broker  │────►│ Celery Worker   │
│ (单实例)     │     │ (消息队列)     │     │ (可多实例)       │
└─────────────┘     └───────────────┘     └────────┬────────┘
                                                   │
                                          获取 Redis 分布式锁
                                                   │
                                          BEGIN TRANSACTION
                                          ├── 批量扣减寿命
                                          ├── 写入变更日志
                                          ├── 生成勾魂任务
                                          COMMIT TRANSACTION
                                                   │
                                          释放分布式锁
```

### 2. 幂等性设计 — 三层防护

| 层级 | 机制 | 说明 |
|------|------|------|
| 第一层：任务级 | Celery task_id 去重 | Celery 自身的任务去重机制 |
| 第二层：锁级 | Redis 分布式锁 | `SET lifespan:decay:{date} NX EX 3600`，同一天只允许一个任务执行 |
| 第三层：数据级 | lifespan_log 唯一索引 | `(user_id, change_type, DATE(created_at))` 联合唯一索引，防止同一天重复扣减 |

```python
@celery_app.task(name="lifespan.daily_decay", bind=True)
def daily_lifespan_decay(self, target_date: str = None):
    """每日寿命衰减任务"""
    target_date = target_date or date.today().isoformat()

    # 第二层：Redis 分布式锁
    lock_key = f"lifespan:decay:{target_date}"
    acquired = redis_client.set(lock_key, "locked", nx=True, ex=3600)
    if not acquired:
        logger.info(f"寿命衰减任务已执行过: {target_date}")
        return {"status": "skipped", "reason": "already_executed"}

    try:
        # 第三层：数据库事务 + 幂等校验
        with db_session() as db:
            # 检查今天是否已执行（查 lifespan_log）
            existing = db.execute(
                select(func.count()).select_from(LifespanLog)
                .where(
                    LifespanLog.change_type == "daily_decay",
                    func.date(LifespanLog.created_at) == target_date
                )
            ).scalar()

            if existing > 0:
                logger.info(f"数据库已有衰减记录: {target_date}")
                return {"status": "skipped", "reason": "db_already_has_records"}

            # 执行批量扣减
            active_users = db.execute(
                select(UserLife)
                .where(UserLife.status == "active", UserLife.lifespan > 0)
            ).scalars().all()

            zero_lifespan_users = []
            for user in active_users:
                user.lifespan -= 1
                # 写入变更日志
                db.add(LifespanLog(
                    user_id=user.id,
                    change_type="daily_decay",
                    change_amount=-1,
                    operator_id=None,  # 系统自动
                    reason=f"daily_decay_{target_date}"
                ))
                if user.lifespan == 0:
                    zero_lifespan_users.append(user)

            # 寿命归零 → 生成勾魂任务
            for user in zero_lifespan_users:
                db.add(SoulHarvestTask(
                    user_id=user.id,
                    status="pending"
                ))
                # 可选：将用户状态改为 awaiting_harvest
                user.status = "awaiting_harvest"

            db.commit()

            logger.info(
                f"寿命衰减完成: 日期={target_date}, "
                f"扣减用户数={len(active_users)}, "
                f"归零用户数={len(zero_lifespan_users)}"
            )
            return {
                "status": "success",
                "decayed_count": len(active_users),
                "zero_lifespan_count": len(zero_lifespan_users)
            }

    except Exception as e:
        logger.error(f"寿命衰减任务失败: {target_date}, error={e}")
        # 任务失败时删除锁，允许重试
        redis_client.delete(lock_key)
        raise self.retry(exc=e, countdown=60, max_retries=3)
```

### 3. 失败重试 — Celery 内建机制

Celery 提供内建的重试机制（`self.retry()`），支持配置重试次数、重试间隔、指数退避。APScheduler 需要自行实现重试逻辑。

```python
# Celery 任务配置
@celery_app.task(
    bind=True,
    name="lifespan.daily_decay",
    max_retries=3,               # 最多重试 3 次
    default_retry_delay=60,      # 重试间隔 60 秒
    acks_late=True,              # 任务完成后才 ACK（防止 Worker 崩溃丢失任务）
    reject_on_worker_lost=True   # Worker 丢失时拒绝任务（重新入队）
)
```

### 4. 可观测性 — 任务执行监控

Celery 配合 Flower（实时监控面板）可以查看：
- 任务执行状态（PENDING / STARTED / SUCCESS / FAILURE / RETRY）
- 执行耗时、开始/结束时间
- Worker 状态、队列深度
- 历史执行记录

APScheduler 只能通过日志自行实现监控。

### 5. 未来扩展性

虽然当前只有"寿命衰减"一个定时任务，但系统未来可能需要：
- 定时清理过期的待领取勾魂任务
- 定时统计日报/周报数据
- 定时推送通知（如"你的寿命只剩 7 天"）
- 勾魂任务超时自动回收（小鬼领取后 N 天未完成 → 自动释放）

Celery 的任务队列架构天然支持这些扩展。APScheduler 虽也能做，但缺少任务分发、优先级队列等能力。

---

## 后果

### 正面后果

1. **分布式安全**：Beat 单实例 + Redis 锁 + DB 幂等，三重保障不重复执行
2. **自动重试**：任务失败自动重试，减少人工干预
3. **可观测**：Flower 监控面板 + Celery 结果存储，任务执行全链路可追踪
4. **可扩展**：未来新增定时任务只需添加 Celery task + Beat 配置
5. **异步执行**：耗时任务（如批量处理大量用户）在 Worker 进程执行，不阻塞 API

### 负面后果

1. **架构复杂度增加**：需维护 Celery Worker + Celery Beat 两个额外进程。缓解：Docker Compose 统一编排，开发体验无感知。
2. **Redis 依赖**：需额外部署 Redis。但 Redis 已用于 JWT 黑名单和缓存，不增加额外组件。
3. **调试复杂度**：异步任务的调试比同步代码复杂。缓解：开发环境可使用 `task_always_eager=True` 配置，将 Celery 任务降级为同步执行，便于调试。

### 中性后果

1. **Celery 配置有一定学习成本**：但 Celery 是 Python 生态最成熟的任务队列，文档完善，社区活跃。
2. **Redis 同时充当 Broker 和 Result Backend**：生产环境数据量大时可分离为独立 Redis 实例，但 MVP 阶段共用即可。

---

## 备选方案评估

### 方案 B：APScheduler

**优势**：
- 轻量级，无需额外组件（进程内调度）
- 配置简单，学习成本低
- 支持 cron 风格和 interval 风格调度

**劣势**：
- **多实例重复执行风险**：APScheduler 是进程内调度器，每个 API 实例都会触发定时任务。需自行实现分布式锁（基于 Redis 或数据库），增加开发量和出错风险。
- **无任务队列**：不支持任务优先级、任务路由、工作流编排。
- **重试机制弱**：需自行实现重试逻辑。
- **监控能力弱**：无内建监控面板，只能靠日志。
- **扩展性差**：未来新增异步任务（非定时）时仍需引入 Celery。

**结论**：适合单实例部署的简单项目。本项目有水平扩展需求，且用户注重数据一致性，APScheduler 的多实例重复执行风险是不可接受的。

### 方案 C：FastAPI BackgroundTasks + 外部 Cron

**优势**：
- 最轻量，无需任何额外组件
- 外部 cron 调用一个 API 端点触发任务

**劣势**：
- **完全依赖外部 cron**：需配置服务器 crontab，不可移植（Docker 环境需额外处理）
- **无重试机制**：API 调用失败需自行处理
- **无分布式安全**：多个实例都有 API 端点，cron 可能调用到不同实例
- **无任务队列**：不支持异步任务
- **监控完全依赖日志**

**结论**：仅适合极简原型。本项目的数据一致性要求使其不可行。

---

## 寿命衰减任务并发安全设计

### 场景分析

| 场景 | 风险 | 防护机制 |
|------|------|---------|
| Beat 重复触发 | 寿命被扣减多次 | Celery task_id 去重 + Redis 锁 |
| Worker 崩溃后重启 | 任务可能重新执行 | `acks_late=True` + DB 幂等校验 |
| 多 Worker 实例同时执行 | 重复扣减 | Redis 分布式锁（`SET NX EX`） |
| 任务执行中数据库故障 | 部分扣减、部分未扣减 | 数据库事务原子性（全部成功或全部回滚） |
| 任务执行超时 | 锁过期后另一实例开始执行 | 锁 TTL 设为 3600s（远超任务执行时间）+ DB 幂等校验兜底 |

### 事务边界

```
BEGIN TRANSACTION
  ├── 1. 幂等校验：查询 lifespan_log 今日是否已有 daily_decay 记录
  │      └── 有 → 跳过，返回 skipped
  │
  ├── 2. 查询所有 status=active 且 lifespan > 0 的用户
  │
  ├── 3. 批量扣减：lifespan = lifespan - 1
  │
  ├── 4. 写入 lifespan_log（change_type=daily_decay, change_amount=-1）
  │
  ├── 5. 检测 lifespan = 0 的用户
  │      └── 生成 soul_harvest_task（status=pending）
  │      └── 更新 user.status = awaiting_harvest
  │
COMMIT TRANSACTION
  └── 失败 → ROLLBACK + 删除 Redis 锁 + 触发重试
```

**关键点**：步骤 3-5 在同一事务内完成，保证"扣减寿命 + 写日志 + 生成任务"的原子性。任一步骤失败，整个事务回滚，不会出现"扣了寿命但没生成任务"的不一致状态。

---

## Beat 调度配置

```python
# app/tasks/celery_app.py

from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "yama",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.tasks.lifespan_task"]
)

# Celery 配置
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,

    # 可靠性配置
    task_acks_late=True,              # 完成后才 ACK
    task_reject_on_worker_lost=True,  # Worker 丢失时拒绝任务
    worker_prefetch_multiplier=1,     # 每次只预取 1 个任务（防止长任务阻塞）

    # 开发环境：同步执行（便于调试）
    task_always_eager=settings.CELERY_EAGER_MODE,
)

# Beat 定时调度表
celery_app.conf.beat_schedule = {
    # 每日 00:00 执行寿命衰减
    "daily-lifespan-decay": {
        "task": "lifespan.daily_decay",
        "schedule": crontab(hour=0, minute=0),
    },

    # 预留：每小时检查勾魂任务超时（未来扩展）
    # "check-task-timeout": {
    #     "task": "task.check_timeout",
    #     "schedule": crontab(minute="*/60"),
    # },
}
```

---

## 相关文档

- [技术架构文档](../01-tech-architecture.md)
- [ADR-001: 后端框架选型](./ADR-001-backend-framework.md)
- [数据库设计](../02-database-design.md) — lifespan_log 幂等唯一索引设计