# 阎王生死簿管理系统 — 实施计划

> **执行方式**: VSCode + CodeBuddy 插件逐步生成代码  
> **参考文档**: `design/gdd/` (设计) + `docs/architecture/` (技术架构)  
> **目标**: 12 步完成 MVP，每步可独立验证

---

## 使用方法

1. 每一步先阅读「目标」和「关键文件」
2. 将「CodeBuddy Prompt」复制到 VSCode CodeBuddy 中执行
3. 按「验收标准」验证该步是否完成
4. 完成后进入下一步

---

## Step 0: 项目脚手架 + Docker Compose

### 目标
搭建项目目录结构，配置 Docker Compose 一键启动开发环境。

### 关键文件
```
yama/
├── docker-compose.yml          # MySQL + Redis + API + Worker + Beat
├── backend/
│   ├── pyproject.toml           # Python 依赖
│   ├── .env.example
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py              # FastAPI 入口（空壳）
│   └── Dockerfile
├── frontend/
│   ├── package.json             # 根 package.json
│   ├── pnpm-workspace.yaml
│   ├── turbo.json
│   └── packages/
│       ├── shared/
│       ├── life-app/
│       ├── ghost-app/
│       └── admin-app/
└── nginx/
    └── nginx.conf
```

### CodeBuddy Prompt
```
帮我创建一个项目脚手架，项目名 yama，包含：
1. docker-compose.yml：编排 MySQL 8.0（端口3306，root密码yama123，数据库名yama_db）、Redis 7（端口6379）、FastAPI后端（端口8000，挂载源码热重载）、Celery Worker、Celery Beat
2. backend/pyproject.toml：FastAPI 0.111+、SQLAlchemy 2.0+、aiomysql、Pydantic 2.7+、pydantic-settings、Alembic、Celery 5.4+、redis、passlib[bcrypt]、python-jose[cryptography]、pytest、httpx、uvicorn
3. backend/app/main.py：FastAPI 应用入口，挂载一个健康检查接口 GET /health 返回 {"status": "ok"}
4. backend/Dockerfile：基于 python:3.12-slim 的多阶段构建
5. frontend 根目录的 pnpm-workspace.yaml 和 turbo.json 配置
请参考 docs/architecture/01-tech-architecture.md 中的目录结构。
```

### 验收标准
- [ ] `docker-compose up -d` 能启动 MySQL + Redis
- [ ] 访问 `http://localhost:8000/health` 返回 `{"status": "ok"}`
- [ ] `mysql -h 127.0.0.1 -uroot -pyama123 yama_db` 能连上数据库

---

## Step 1: 数据库建表 + Alembic 迁移

### 目标
创建全部 7 张表的 DDL，配置 Alembic 迁移，写入种子数据。

### 关键文件
```
backend/
├── app/models/
│   ├── base.py                  # DeclarativeBase + TimestampMixin
│   ├── user_life.py             # 人生系统用户表
│   ├── ghost.py                 # 小鬼表
│   ├── soul_harvest_task.py     # 勾魂任务表
│   ├── admin_user.py            # 后台用户表
│   ├── lifespan_log.py          # 寿命变更日志表
│   ├── merit_log.py             # 功德变更日志表
│   └── identity_config.py       # 身份配置表
├── alembic/
│   ├── env.py
│   └── versions/
│       └── 0001_initial.py      # 初始迁移
├── alembic.ini
└── scripts/
    ├── init_db.py               # 初始化 + 种子数据
    └── seed_identity_config.py  # 身份配置种子
```

### CodeBuddy Prompt
```
帮我创建数据库模型和迁移，参考 docs/architecture/02-database-design.md 中的完整DDL：

1. app/models/base.py：定义 DeclarativeBase 和 TimestampMixin（created_at + updated_at，DATETIME(3) 毫秒精度，默认 CURRENT_TIMESTAMP(3)）
2. 7 个 ORM 模型文件，严格按 DDL 定义字段类型、约束（CHECK）、索引：
   - user_life: id(BIGINT PK), username(VARCHAR50 UK), password_hash(VARCHAR255), identity_type(TINYINT 1-4), lifespan(INT), merit(INT), status(TINYINT 1-4)
   - ghost: id, ghost_name(UK), password_hash, total_merit, level, status, created_at
   - soul_harvest_task: id, user_id, status(VARCHAR pending/claimed/completed/failed), ghost_id(NULL), merit_reward, created_at, claimed_at, completed_at
   - admin_user: id, username(UK), password_hash, role(VARCHAR yama/judge), status, created_at
   - lifespan_log: id, user_id, change_type, change_amount, lifespan_before, lifespan_after, operator_id(NULL), reason, created_at + UNIQUE(user_id, change_type, DATE(created_at))
   - merit_log: id, target_type, target_id, change_type, change_amount, merit_before, merit_after, task_id(NULL), operator_id(NULL), reason, created_at
   - identity_config: identity_type(PK), lifespan_min, lifespan_max, probability_weight, description
3. 配置 Alembic：alembic.ini + env.py（使用 async engine）
4. 生成初始迁移 0001_initial.py
5. scripts/init_db.py：创建数据库 + 运行迁移 + 写入种子数据（identity_config 4行 + 默认阎王账号 + 测试小鬼）

所有索引和 CHECK 约束必须完整定义。lifespan_log 的幂等唯一索引使用函数索引 (DATE(created_at))。
```

### 验收标准
- [ ] `alembic upgrade head` 成功建表
- [ ] `SELECT * FROM identity_config` 返回 4 行数据
- [ ] `SELECT * FROM admin_user WHERE role='yama'` 有 1 条记录

---

## Step 2: 核心基础设施

### 目标
搭建配置管理、数据库连接、Redis 连接、全局异常处理、统一响应格式。

### 关键文件
```
backend/app/core/
├── config.py                    # pydantic-settings 配置
├── database.py                  # AsyncEngine + AsyncSession 工厂
├── redis.py                     # Redis 异步连接池
├── security.py                  # JWT 签发/验证 + bcrypt 密码哈希
├── exceptions.py                # BizError 业务异常基类
└── exception_handlers.py        # 全局异常处理器
backend/app/schemas/
└── common.py                    # ApiResponse[T] + PageResponse
```

### CodeBuddy Prompt
```
帮我创建 FastAPI 核心基础设施：

1. app/core/config.py：使用 pydantic-settings 从 .env 读取配置
   - DATABASE_URL: mysql+aiomysql://root:yama123@localhost:3306/yama_db
   - REDIS_URL: redis://localhost:6379/0
   - JWT_SECRET: yama-secret-key-change-in-production
   - JWT_ALGORITHM: HS256
   - ACCESS_TOKEN_EXPIRE_MINUTES: 120
   - REFRESH_TOKEN_EXPIRE_DAYS: 7
   - CELERY_BROKER_URL: redis://localhost:6379/1

2. app/core/database.py：
   - 创建 async_engine 和 AsyncSessionLocal（async sessionmaker）
   - get_db() 异步生成器依赖

3. app/core/redis.py：创建 Redis 异步连接池

4. app/core/security.py：
   - create_access_token(sub, type, role) -> str
   - create_refresh_token(sub, type, role) -> str
   - verify_token(token) -> dict
   - hash_password(password) -> str（bcrypt）
   - verify_password(plain, hashed) -> bool

5. app/core/exceptions.py：
   - BizError(code, message) 基类
   - 常见子类：NotFoundError(40401), AuthError(40101), PermissionError(40301), ConflictError(40901)

6. app/core/exception_handlers.py：
   - 注册全局异常处理器，统一返回 {"code": xxx, "message": xxx, "data": null, "timestamp": "..."}

7. app/schemas/common.py：
   - ApiResponse[T] 泛型响应模型 {code, message, data, timestamp}
   - PageResponse[T] 分页响应模型 {items, total, page, page_size, total_pages}
   - success_response(data) 快速构造成功响应
   - error_response(code, message) 快速构造错误响应

8. 更新 app/main.py：挂载异常处理器、CORS 中间件、路由前缀 /api/v1
```

### 验收标准
- [ ] `GET /health` 返回统一格式 `{"code": 0, "message": "success", "data": {"status": "ok"}, "timestamp": "..."}`
- [ ] 访问不存在的接口返回 `{"code": 40401, "message": "资源不存在", "data": null, ...}`

---

## Step 3: 认证系统（三端登录/注册）

### 目标
实现人生系统注册、小鬼登录、后管登录，JWT 签发与验证，角色权限校验依赖。

### 关键文件
```
backend/app/
├── schemas/
│   └── auth.py                  # LoginRequest, TokenResponse, RegisterRequest
├── api/
│   ├── deps.py                  # get_current_user, require_role
│   └── v1/
│       ├── life.py              # POST /life/register, POST /life/login
│       ├── ghost.py             # POST /ghost/login
│       └── admin.py             # POST /admin/login
└── services/
    └── auth_service.py          # 注册、登录、Token 签发逻辑
```

### CodeBuddy Prompt
```
帮我实现三端认证系统：

1. app/schemas/auth.py：
   - RegisterRequest: username(str 2-50), password(str 6-100)
   - LoginRequest: username(str), password(str)
   - TokenResponse: access_token(str), refresh_token(str), token_type("bearer"), expires_in(int)

2. app/api/deps.py：
   - get_current_user(token=Depends(oauth2_scheme)) -> 解析JWT返回 {id, type, role}
   - require_life_user() -> 校验 type="life"
   - require_ghost_user() -> 校验 type="ghost"
   - require_admin() -> 校验 type="admin"
   - require_yama() -> 校验 type="admin" AND role="yama"

3. app/services/auth_service.py：
   - register_life_user(db, username, password):
     * 检查 username 唯一性
     * bcrypt 哈希密码
     * 调用 IdentityService 生成随机身份和寿命（下一步实现，这里先占位用随机数）
     * 插入 user_life 表
     * 签发 JWT 返回 TokenResponse
   - login_life_user(db, username, password): 校验密码，签发JWT
   - login_ghost(db, ghost_name, password): 校验密码，签发JWT
   - login_admin(db, username, password): 校验密码，签发JWT

4. app/api/v1/life.py：POST /life/register, POST /life/login
5. app/api/v1/ghost.py：POST /ghost/login
6. app/api/v1/admin.py：POST /admin/login

7. 更新 main.py 挂载三个路由器，前缀分别为 /api/v1/life, /api/v1/ghost, /api/v1/admin

所有接口返回统一 ApiResponse 格式。密码校验失败返回 40101 错误码。
```

### 验收标准
- [ ] `POST /api/v1/life/register` 能注册用户，返回 JWT
- [ ] `POST /api/v1/ghost/login` 能用种子小鬼登录
- [ ] `POST /api/v1/admin/login` 能用阎王账号登录
- [ ] 无 Token 访问需认证接口返回 40101

---

## Step 4: 身份随机生成系统

### 目标
实现加权概率随机身份生成，从 identity_config 表读取配置。

### 关键文件
```
backend/app/services/
└── identity_service.py          # 随机身份生成
```

### CodeBuddy Prompt
```
帮我实现身份随机生成服务，参考 docs/architecture/adr/ADR-003-identity-generation.md 和 design/gdd/systems/04-identity-system.md：

1. app/services/identity_service.py：
   - generate_identity(db) -> (identity_type: int, lifespan: int, identity_name: str)
   - 实现逻辑：
     * 从 identity_config 表读取所有配置行
     * 按 probability_weight 做加权随机选择身份类型
     * 在 [lifespan_min, lifespan_max] 范围内随机生成寿命
     * 返回 identity_type(1-4), lifespan, identity_name("人类"/"动物"/"植物"/"微生物")
   - 使用 random.choices(weights=...) 做加权随机
   - 使用 random.randint(min, max) 做范围随机

2. 更新 app/services/auth_service.py 中的 register_life_user：
   - 调用 identity_service.generate_identity(db) 替换占位代码
   - 将返回的 identity_type 和 lifespan 写入 user_life 表

3. 在 /life/register 的响应中增加字段：identity_type, lifespan, identity_name
   响应 Schema：RegisterResponse { id, username, identity_type, identity_name, lifespan, merit: 0 }
```

### 验收标准
- [ ] 注册 10 个用户，身份类型分布大致符合权重比例（人类35%/动物15%/植物10%/微生物40%）
- [ ] 人类寿命在 1-100 范围内，微生物在 1-10 范围内
- [ ] 响应包含 identity_name 字段

---

## Step 5: 寿命系统 + Celery 定时任务

### 目标
实现寿命查询接口、管理员手动调整寿命接口、Celery 每日衰减定时任务（三层幂等）。

### 关键文件
```
backend/app/
├── services/
│   └── lifespan_service.py      # 查询寿命、手动调整、衰减逻辑
├── tasks/
│   ├── celery_app.py            # Celery 实例 + Beat 调度表
│   └── lifespan_task.py         # 寿命衰减定时任务
├── api/v1/
│   ├── life.py                  # += GET /life/lifespan
│   └── admin.py                 # += PUT /admin/users/{id}/lifespan
└── repositories/
    └── user_life_repo.py        # 用户数据访问层
```

### CodeBuddy Prompt
```
帮我实现寿命系统和 Celery 定时任务，参考 docs/architecture/adr/ADR-002-scheduler.md 和 design/gdd/systems/01-lifespan-system.md：

1. app/repositories/user_life_repo.py：
   - get_by_id(db, user_id) -> UserLife
   - get_active_users(db) -> List[UserLife]（status=1 AND lifespan>0）
   - update_lifespan(db, user_id, new_lifespan)
   - batch_decrement_lifespan(db, user_ids: List[int])

2. app/services/lifespan_service.py：
   - get_lifespan(db, user_id) -> {lifespan, identity_type, identity_name}
   - adjust_lifespan(db, user_id, delta, operator_id, reason):
     * 行锁 SELECT FOR UPDATE 用户
     * lifespan_after = max(0, lifespan_before + delta)
     * 更新 user_life.lifespan
     * 写入 lifespan_log（change_type="manual_adjust", before/after, operator_id, reason）
     * 如果 lifespan_after == 0，调用 task_service 生成勾魂任务（下一步实现，先占位）
     * 全部在同一事务内
   - daily_decay(db):
     * 查询所有 status=1 AND lifespan>0 的用户
     * 批量 UPDATE lifespan = lifespan - 1
     * 逐条写入 lifespan_log（change_type="daily_decay", change_amount=-1）
     * 检测 lifespan=0 的用户，生成勾魂任务（先占位）
     * 分批处理，每批 1000 条

3. app/tasks/celery_app.py：
   - 创建 Celery 实例，broker=redis://localhost:6379/1
   - Beat 调度表：每日 00:00 执行 lifespan_decay_task
   - 配置 task_routes、task_time_limit

4. app/tasks/lifespan_task.py：
   - @celery_app.task(name="lifespan_decay")
   - 三层幂等防护：
     * 第一层：Redis 分布式锁 SET lifespan:decay:{date} NX EX 3600
     * 第二层：锁获取失败则跳过
     * 第三层：数据库 lifespan_log 唯一索引兜底
   - 执行 daily_decay(db)
   - 记录执行日志

5. API 接口：
   - GET /api/v1/life/lifespan：返回当前用户寿命（需 life 用户认证）
   - PUT /api/v1/admin/users/{user_id}/lifespan：管理员调整寿命（需 admin 认证）
     请求体：{ delta: int, reason: str }
     判官只能减寿命，阎王可增可减
```

### 验收标准
- [ ] `GET /api/v1/life/lifespan` 返回当前用户寿命
- [ ] `PUT /api/v1/admin/users/1/lifespan` 传入 `{"delta": -5, "reason": "测试扣减"}` 后寿命减少5
- [ ] `SELECT * FROM lifespan_log WHERE user_id=1` 有对应记录
- [ ] 手动触发 Celery 任务 `lifespan_decay.delay()` 后，所有活跃用户寿命减1
- [ ] 重复触发不重复扣减（幂等性验证）

---

## Step 6: 勾魂任务系统

### 目标
实现勾魂任务的生成、查看、领取、完成完整流程，含并发安全行锁。

### 关键文件
```
backend/app/
├── repositories/
│   └── task_repo.py             # 任务数据访问层
├── services/
│   └── task_service.py          # 任务生命周期管理
├── schemas/
│   └── task.py                  # TaskResponse, TaskListResponse
├── api/v1/
│   ├── ghost.py                 # += GET /ghost/tasks, POST /ghost/tasks/{id}/claim, POST /ghost/tasks/{id}/complete
│   └── admin.py                 # += GET /admin/tasks
```

### CodeBuddy Prompt
```
帮我实现勾魂任务系统，参考 docs/architecture/02-database-design.md 中的事务伪代码和 design/gdd/systems/03-soul-harvesting-system.md：

1. app/repositories/task_repo.py：
   - create_task(db, user_id, merit_reward=10) -> SoulHarvestTask
   - get_pending_tasks(db, page, page_size) -> List[SoulHarvestTask]（status='pending' ORDER BY created_at）
   - get_by_id_for_update(db, task_id) -> SoulHarvestTask（SELECT FOR UPDATE）
   - get_my_tasks(db, ghost_id, page, page_size) -> List[SoulHarvestTask]
   - update_status(db, task_id, status, ghost_id=None)

2. app/services/task_service.py：
   - generate_soul_task(db, user_id):
     * 检查是否已有 pending/claimed 任务（防止重复生成）
     * INSERT soul_harvest_task (user_id, status='pending', merit_reward=10)
     * 更新 user_life.status = 2（待勾魂）
   - get_pending_tasks(db, page, page_size) -> PageResponse
   - claim_task(db, task_id, ghost_id):
     * 事务内 SELECT FOR UPDATE WHERE id=? AND status='pending'
     * 如果不存在返回 40901 "任务不存在或已被领取"
     * UPDATE status='claimed', ghost_id=?, claimed_at=now()
   - complete_task(db, task_id, ghost_id):
     * 事务内 SELECT FOR UPDATE 任务（验证 ghost_id 归属 + status='claimed'）
     * SELECT FOR UPDATE 小鬼（防功德并发）
     * UPDATE task status='completed', completed_at=now()
     * UPDATE ghost.total_merit += task.merit_reward
     * INSERT merit_log (target_type='ghost', change_type='task_complete', before/after, task_id)
     * UPDATE user_life.status = 3（已死亡）
     * 全部同一事务
   - get_my_tasks(db, ghost_id, page, page_size)
   - get_all_tasks(db, filters, page, page_size)  # 后管用

3. app/schemas/task.py：
   - TaskResponse: id, user_id, user_username, status, ghost_id, merit_reward, created_at, claimed_at, completed_at
   - ClaimResponse: task_id, status, message

4. API 接口（小鬼端）：
   - GET /api/v1/ghost/tasks?page=1&page_size=20：待领取任务列表
   - POST /api/v1/ghost/tasks/{task_id}/claim：领取任务
   - POST /api/v1/ghost/tasks/{task_id}/complete：完成任务
   - GET /api/v1/ghost/my-tasks?page=1&page_size=20：我的任务列表

5. API 接口（后管端）：
   - GET /api/v1/admin/tasks?status=pending&page=1：任务列表（支持状态筛选）

6. 更新 lifespan_service.py 中的占位代码：
   - daily_decay 中检测 lifespan=0 时调用 task_service.generate_soul_task
   - adjust_lifespan 中 lifespan=0 时同样调用
```

### 验收标准
- [ ] 将某用户寿命调为 0 后，`SELECT * FROM soul_harvest_task WHERE user_id=?` 有 pending 任务
- [ ] 小鬼登录后 `GET /api/v1/ghost/tasks` 能看到待领取任务
- [ ] `POST /api/v1/ghost/tasks/{id}/claim` 领取成功，任务状态变为 claimed
- [ ] `POST /api/v1/ghost/tasks/{id}/complete` 完成后：任务 completed + 小鬼功德增加 + 用户状态变已死亡 + merit_log 有记录
- [ ] 两个小鬼同时领取同一任务，只有一个成功（并发安全）

---

## Step 7: 功德系统 + 日志查询

### 目标
实现功德查询、管理员调整功德、功德/寿命变更日志查询。

### 关键文件
```
backend/app/
├── repositories/
│   ├── merit_log_repo.py        # 功德日志数据访问
│   └── lifespan_log_repo.py     # 寿命日志数据访问
├── services/
│   └── merit_service.py         # 功德查询、手动调整
├── schemas/
│   └── log.py                   # LogResponse, LogListResponse
├── api/v1/
│   ├── ghost.py                 # += GET /ghost/merit
│   ├── life.py                  # += GET /life/profile
│   └── admin.py                 # += PUT /admin/users/{id}/merit, GET /admin/logs/lifespan, GET /admin/logs/merit, GET /admin/ghosts, GET /admin/ghosts/{id}
```

### CodeBuddy Prompt
```
帮我实现功德系统和日志查询，参考 design/gdd/systems/02-merit-economy-system.md：

1. app/repositories/merit_log_repo.py：
   - get_by_target(db, target_type, target_id, page, page_size)
   - get_by_date_range(db, start, end, page, page_size)
   - get_by_operator(db, operator_id, page, page_size)

2. app/repositories/lifespan_log_repo.py：
   - get_by_user(db, user_id, page, page_size)
   - get_by_date_range(db, start, end, page, page_size)
   - get_by_operator(db, operator_id, page, page_size)

3. app/services/merit_service.py：
   - get_ghost_merit(db, ghost_id) -> {total_merit, level, rank}
     * rank: 查询 ghost 表中 total_merit > 当前小鬼功德的数量 + 1
   - get_life_merit(db, user_id) -> {merit, identity_type, identity_name}
   - adjust_merit(db, target_type, target_id, delta, operator_id, reason):
     * 行锁目标（user_life 或 ghost）
     * 更新 merit
     * 写入 merit_log（before/after, operator_id, reason）
     * 同一事务

4. app/schemas/log.py：
   - LifespanLogResponse: id, user_id, change_type, change_amount, lifespan_before, lifespan_after, operator_name, reason, created_at
   - MeritLogResponse: id, target_type, target_id, change_type, change_amount, merit_before, merit_after, task_id, operator_name, reason, created_at

5. API 接口：
   - GET /api/v1/ghost/merit：小鬼查看自己功德和排行
   - GET /api/v1/life/profile：用户查看个人信息（含功德）
   - PUT /api/v1/admin/users/{user_id}/merit：管理员调整用户功德 { delta, reason }
   - PUT /api/v1/admin/ghosts/{ghost_id}/merit：管理员调整小鬼功德
   - GET /api/v1/admin/logs/lifespan?user_id=&start=&end=&page=：寿命变更日志
   - GET /api/v1/admin/logs/merit?target_type=&target_id=&start=&end=&page=：功德变更日志
   - GET /api/v1/admin/ghosts?page=：小鬼列表（含功德、等级、完成任务数）
   - GET /api/v1/admin/ghosts/{ghost_id}：小鬼详情（含任务记录）
   - GET /api/v1/admin/users?page=&status=&identity_type=：用户列表（含筛选）

   判官权限：只能查看日志和列表，不能调整寿命/功德（PUT 接口返回 40301）
```

### 验收标准
- [ ] 小鬼查看功德返回 total_merit 和 rank
- [ ] 阎王调整用户功德后，merit_log 有对应记录
- [ ] 判官尝试调整寿命返回 40301 权限不足
- [ ] 日志查询支持按用户、时间范围筛选和分页
- [ ] 后管用户列表支持按状态和身份类型筛选

---

## Step 8: 前端共享包 + 人生系统 SPA

### 目标
搭建前端 Monorepo 基础设施（shared 包），实现人生系统注册和寿命查看页面。

### 关键文件
```
frontend/packages/
├── shared/
│   ├── src/
│   │   ├── types/
│   │   │   ├── common.ts        # ApiResponse<T>, PageResponse<T>
│   │   │   ├── life.ts          # RegisterRequest, RegisterResponse, LifespanResponse
│   │   │   ├── ghost.ts
│   │   │   └── admin.ts
│   │   ├── api/
│   │   │   ├── client.ts        # Axios 实例 + 拦截器（JWT 注入 + 错误处理）
│   │   │   └── life.ts          # 人生系统 API 客户端
│   │   ├── hooks/
│   │   │   └── useAuth.ts       # 认证 Hook（localStorage token 管理）
│   │   └── utils/
│   │       ├── format.ts        # 日期格式化、数字格式化
│   │       └── constants.ts     # 身份类型映射、状态映射
│   └── package.json
├── life-app/
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx              # 路由定义
│   │   ├── pages/
│   │   │   ├── Register.tsx     # 注册页
│   │   │   └── Lifespan.tsx     # 寿命查看页
│   │   ├── components/
│   │   │   └── IdentityCard.tsx # 身份卡片展示
│   │   └── store/
│   │       └── authStore.ts     # Zustand 认证状态
│   ├── index.html
│   ├── vite.config.ts
│   └── package.json
```

### CodeBuddy Prompt
```
帮我创建前端共享包和人生系统SPA，参考 docs/architecture/04-frontend-architecture.md：

1. packages/shared/src/types/common.ts：
   - ApiResponse<T> { code: number, message: string, data: T, timestamp: string }
   - PageResponse<T> { items: T[], total: number, page: number, page_size: number, total_pages: number }

2. packages/shared/src/types/life.ts：
   - RegisterRequest { username: string, password: string }
   - RegisterResponse { id: number, username: string, identity_type: number, identity_name: string, lifespan: number, merit: number }
   - LifespanResponse { lifespan: number, identity_type: number, identity_name: string, merit: number }

3. packages/shared/src/api/client.ts：
   - Axios 实例，baseURL = "/api/v1"
   - 请求拦截器：从 localStorage 读取 access_token，添加 Authorization header
   - 响应拦截器：code !== 0 时抛错，401 跳转登录页

4. packages/shared/src/api/life.ts：
   - register(data: RegisterRequest) -> Promise<RegisterResponse>
   - getLifespan() -> Promise<LifespanResponse>

5. packages/shared/src/utils/constants.ts：
   - IDENTITY_MAP: { 1: "人类", 2: "动物", 3: "植物", 4: "微生物" }
   - IDENTITY_COLORS: 各身份对应的颜色
   - USER_STATUS_MAP: { 1: "活跃", 2: "待勾魂", 3: "已死亡", 4: "封禁" }

6. packages/shared/src/hooks/useAuth.ts：
   - useAuth() 返回 { token, user, login, logout, isAuthenticated }

7. life-app 注册页 Register.tsx：
   - 用户名 + 密码输入表单（Ant Design Form）
   - 提交调用 register API
   - 注册成功后展示身份卡片（IdentityCard 组件）：显示身份类型、寿命、功德
   - 身份卡片要有视觉冲击力：大字号身份名、寿命数字突出、不同身份不同配色

8. life-app 寿命查看页 Lifespan.tsx：
   - 登录后展示用户寿命倒计时（大数字）
   - 身份类型标签
   - 功德值展示
   - 使用 Ant Design Card + Statistic 组件

9. life-app App.tsx 路由：
   - /register -> Register
   - /lifespan -> Lifespan（需登录）
   - 未登录自动跳转 /register
```

### 验收标准
- [ ] `pnpm install` + `pnpm dev` 启动 life-app dev server
- [ ] 注册页能填写用户名密码并提交
- [ ] 注册成功后展示身份卡片，显示身份类型和寿命
- [ ] 寿命查看页显示当前用户寿命

---

## Step 9: 小鬼系统 SPA

### 目标
实现小鬼系统登录、任务看板、领取/完成任务、功德面板。

### 关键文件
```
frontend/packages/ghost-app/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── pages/
│   │   ├── Login.tsx            # 小鬼登录
│   │   ├── TaskList.tsx         # 待领取任务看板
│   │   ├── MyTasks.tsx          # 我的任务（已领取/已完成）
│   │   └── Merit.tsx            # 功德面板 + 排行榜
│   ├── components/
│   │   └── TaskCard.tsx         # 任务卡片
│   └── store/
│       ├── authStore.ts
│       └── taskStore.ts
```

### CodeBuddy Prompt
```
帮我创建小鬼系统SPA：

1. packages/shared/src/types/ghost.ts：
   - GhostLoginRequest { ghost_name: string, password: string }
   - TaskResponse { id: number, user_id: number, user_username: string, status: string, merit_reward: number, created_at: string, claimed_at: string | null, completed_at: string | null }
   - GhostMeritResponse { total_merit: number, level: number, rank: number }

2. packages/shared/src/api/ghost.ts：
   - login(data) -> TokenResponse
   - getPendingTasks(page, page_size) -> PageResponse<TaskResponse>
   - claimTask(task_id) -> { task_id, status, message }
   - completeTask(task_id) -> { task_id, status, message }
   - getMyTasks(page, page_size) -> PageResponse<TaskResponse>
   - getMerit() -> GhostMeritResponse

3. ghost-app Login.tsx：
   - 小鬼名 + 密码登录表单
   - 登录成功跳转任务看板

4. ghost-app TaskList.tsx（待领取任务看板）：
   - Ant Design ProTable 展示待领取任务列表
   - 列：任务ID、目标用户、功德奖励、创建时间、操作（领取按钮）
   - 领取后自动刷新列表
   - 使用 TanStack Query 管理数据获取和缓存

5. ghost-app MyTasks.tsx（我的任务）：
   - Tab 切换：已领取 / 已完成
   - 已领取的任务有"完成"按钮
   - 完成后显示功德获得提示

6. ghost-app Merit.tsx（功德面板）：
   - 大数字展示累计功德
   - 排名展示（第N名）
   - 等级展示
   - 功德变更历史列表

7. ghost-app App.tsx 路由：
   - /login -> Login
   - /tasks -> TaskList（需登录）
   - /my-tasks -> MyTasks（需登录）
   - /merit -> Merit（需登录）
   - 底部导航栏：任务看板 / 我的任务 / 功德

8. TaskCard 组件：
   - 卡片式展示任务信息
   - 不同状态不同颜色边框
   - 功德奖励突出显示
```

### 验收标准
- [ ] 小鬼登录后看到待领取任务列表
- [ ] 点击"领取"后任务从待领取列表消失，出现在我的任务
- [ ] 点击"完成"后功德增加，任务变为已完成
- [ ] 功德面板显示累计功德和排名

---

## Step 10: 后管系统 SPA

### 目标
实现后管系统完整前端：登录、用户管理、任务管理、小鬼管理、日志查看。

### 关键文件
```
frontend/packages/admin-app/
├── src/
│   ├── main.tsx
│   ├── App.tsx
│   ├── layouts/
│   │   └── AdminLayout.tsx      # 侧边栏布局
│   ├── pages/
│   │   ├── Login.tsx
│   │   ├── Dashboard.tsx        # 数据看板
│   │   ├── UserList.tsx         # 用户管理
│   │   ├── TaskList.tsx         # 勾魂任务管理
│   │   ├── GhostList.tsx        # 小鬼管理
│   │   ├── GhostDetail.tsx      # 小鬼详情
│   │   ├── LifespanLog.tsx      # 寿命日志
│   │   └── MeritLog.tsx         # 功德日志
│   ├── components/
│   │   ├── AdjustLifespanModal.tsx
│   │   ├── AdjustMeritModal.tsx
│   │   └── LogTable.tsx
│   └── store/
│       └── authStore.ts
```

### CodeBuddy Prompt
```
帮我创建后管系统SPA，使用 Ant Design Pro 组件风格：

1. packages/shared/src/types/admin.ts：
   - AdminLoginRequest { username: string, password: string }
   - AdminUserListResponse { items: UserListItem[], total, page, page_size }
   - UserListItem { id, username, identity_type, identity_name, lifespan, merit, status, status_name, created_at }
   - AdjustRequest { delta: number, reason: string }
   - TaskListItem { id, user_id, user_username, status, ghost_id, merit_reward, created_at, claimed_at, completed_at }
   - GhostListItem { id, ghost_name, total_merit, level, status, created_at, task_count }
   - LifespanLogItem { id, user_id, change_type, change_amount, lifespan_before, lifespan_after, operator_name, reason, created_at }
   - MeritLogItem { id, target_type, target_id, change_type, change_amount, merit_before, merit_after, task_id, operator_name, reason, created_at }

2. packages/shared/src/api/admin.ts：
   - login, getUsers(page, page_size, status?, identity_type?), adjustLifespan, adjustMerit
   - getTasks(page, page_size, status?), getGhosts(page, page_size), getGhostDetail(id)
   - getLifespanLogs(filters), getMeritLogs(filters)

3. AdminLayout.tsx：
   - Ant Design ProLayout 侧边栏布局
   - 菜单项：数据看板 / 用户管理 / 勾魂任务 / 小鬼管理 / 寿命日志 / 功德日志
   - 顶部显示当前登录管理员角色（阎王/判官）
   - 判官角色隐藏调整操作入口

4. UserList.tsx：
   - ProTable 展示用户列表
   - 筛选：身份类型、状态
   - 操作列：调整寿命（Modal）、调整功德（Modal）
   - 判官只能查看，无操作列

5. TaskList.tsx：
   - ProTable 展示勾魂任务
   - 筛选：任务状态
   - 展示关联用户、领取小鬼

6. GhostList.tsx + GhostDetail.tsx：
   - 列表展示小鬼功德排行
   - 详情页展示小鬼任务记录

7. LifespanLog.tsx + MeritLog.tsx：
   - ProTable 展示日志
   - 筛选：时间范围、用户ID、操作者
   - LogTable 通用组件复用

8. Dashboard.tsx：
   - 统计卡片：总用户数、活跃用户、待领取任务数、小鬼总数
   - 简单图表：身份类型分布饼图、每日注册趋势

9. AdjustLifespanModal / AdjustMeritModal：
   - 表单：增减值（正负）、原因
   - 提交后刷新列表

10. App.tsx 路由：
    - /login -> Login
    - /dashboard -> Dashboard
    - /users -> UserList
    - /tasks -> TaskList
    - /ghosts -> GhostList
    - /ghosts/:id -> GhostDetail
    - /logs/lifespan -> LifespanLog
    - /logs/merit -> MeritLog
    - 全部需 admin 认证，未登录跳转 /login
```

### 验收标准
- [ ] 阎王登录后看到完整侧边栏菜单
- [ ] 判官登录后无调整操作入口
- [ ] 用户列表支持筛选和分页
- [ ] 调整寿命 Modal 提交后用户列表数据刷新
- [ ] 日志页支持时间范围筛选

---

## Step 11: 集成测试 + Bug 修复

### 目标
编写关键路径的自动化测试，修复集成中发现的问题。

### CodeBuddy Prompt
```
帮我编写集成测试，参考 docs/architecture/01-tech-architecture.md 中的测试目录结构：

1. tests/conftest.py：
   - 创建测试数据库（yama_test_db）
   - 提供 async db session fixture
   - 提供 FastAPI TestClient fixture（httpx.AsyncClient）
   - 每个测试用例后回滚事务

2. tests/test_life/test_register.py：
   - test_register_success：注册成功，返回身份和寿命
   - test_register_duplicate_username：重复用户名返回 40901
   - test_register_invalid_password：短密码返回 40001

3. tests/test_ghost/test_claim_task.py：
   - test_claim_success：正常领取
   - test_claim_already_claimed：领取已被领取的任务返回 40901
   - test_claim_concurrent：模拟并发领取（asyncio.gather 两个请求），只有一个成功

4. tests/test_ghost/test_complete_task.py：
   - test_complete_success：完成后功德增加 + 日志写入 + 用户死亡
   - test_complete_not_claimed：完成非 claimed 状态任务返回错误
   - test_complete_wrong_ghost：其他小鬼尝试完成返回错误

5. tests/test_admin/test_adjust_lifespan.py：
   - test_yama_adjust：阎王增减寿命成功
   - test_judge_adjust：判官尝试调整返回 40301
   - test_adjust_to_zero：寿命调为0后生成勾魂任务

6. tests/test_tasks/test_lifespan_decay.py：
   - test_daily_decay：衰减后寿命减1 + 日志写入
   - test_idempotent：重复执行不重复扣减
   - test_zero_generates_task：寿命归零生成勾魂任务

运行所有测试并修复发现的问题。
```

### 验收标准
- [ ] `pytest` 全部通过
- [ ] 并发领取测试验证只有一个成功
- [ ] 幂等性测试验证不重复扣减

---

## Step 12: Docker 部署 + 最终验证

### 目标
配置生产 Dockerfile，完善 docker-compose.yml，端到端验证完整业务流程。

### CodeBuddy Prompt
```
帮我完成部署配置和最终验证：

1. 完善 backend/Dockerfile（多阶段构建）：
   - builder 阶段：安装依赖
   - runtime 阶段：复制 site-packages + 源码
   - CMD: uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2

2. 为三个前端 app 各创建 Dockerfile：
   - builder 阶段：pnpm install + pnpm build
   - runtime 阶段：nginx:alpine + 复制 dist

3. 完善 docker-compose.yml（生产版）：
   - mysql: 持久化卷 + 健康检查
   - redis: 持久化卷
   - api: 依赖 mysql + redis
   - celery-worker: 依赖 mysql + redis
   - celery-beat: 依赖 mysql + redis
   - life-app / ghost-app / admin-app: nginx 静态服务
   - nginx: 反向代理，挂载 nginx.conf
     * /life/* -> life-app:80
     * /ghost/* -> ghost-app:80
     * /admin/* -> admin-app:80
     * /api/* -> api:8000

4. nginx/nginx.conf：
   - upstream 配置
   - SPA history fallback（try_files $uri $uri/ /index.html）
   - API 代理 /api/ -> http://api:8000/api/
   - gzip 压缩

5. 创建 .env.example 完整模板

6. 端到端验证脚本 scripts/e2e_test.sh：
   - 启动 docker-compose
   - 等待服务就绪
   - 注册用户 -> 查看寿命
   - 管理员登录 -> 调整寿命为0
   - 小鬼登录 -> 领取任务 -> 完成任务
   - 验证功德增加 + 日志记录
   - 输出测试报告
```

### 验收标准
- [ ] `docker-compose up -d` 一键启动全部 7 个服务
- [ ] 端到端流程跑通：注册→查寿命→调寿命归零→小鬼领取→完成→功德到账
- [ ] 三端前端页面可正常访问
- [ ] Nginx 反向代理正确分发

---

## 附录：依赖关系图

```
Step 0 (脚手架)
  └─> Step 1 (数据库)
        └─> Step 2 (核心设施)
              └─> Step 3 (认证)
                    └─> Step 4 (身份生成)
                          └─> Step 5 (寿命+Celery)
                                └─> Step 6 (勾魂任务)
                                      └─> Step 7 (功德+日志)
                                            ├─> Step 8 (人生前端)
                                            ├─> Step 9 (小鬼前端)
                                            └─> Step 10 (后管前端)
                                                  └─> Step 11 (测试)
                                                        └─> Step 12 (部署)
```

> Step 8/9/10 可并行开发，互不依赖。如果多人协作，后端做完 Step 7 后三人各做一个前端。

## 附录：每步预估工作量

| Step | 内容 | 复杂度 | CodeBuddy Prompt 数 |
|------|------|--------|---------------------|
| 0 | 项目脚手架 | 低 | 1 |
| 1 | 数据库建表 | 中 | 1 |
| 2 | 核心设施 | 中 | 1 |
| 3 | 认证系统 | 中 | 1 |
| 4 | 身份生成 | 低 | 1 |
| 5 | 寿命+Celery | 高 | 1 |
| 6 | 勾魂任务 | 高 | 1 |
| 7 | 功德+日志 | 中 | 1 |
| 8 | 人生前端 | 中 | 1 |
| 9 | 小鬼前端 | 中 | 1 |
| 10 | 后管前端 | 高 | 1 |
| 11 | 集成测试 | 中 | 1 |
| 12 | 部署 | 低 | 1 |
