# 阎王生死簿管理系统 — 技术架构文档

> **版本**: v1.0  
> **作者**: 程基岩（engineering-lead）  
> **日期**: 2026-07-10  
> **状态**: 初稿待评审

---

## 目录

1. [后端框架选型论证](#1-后端框架选型论证)
2. [整体架构图](#2-整体架构图)
3. [项目目录结构](#3-项目目录结构)
4. [技术栈清单](#4-技术栈清单)
5. [部署架构建议](#5-部署架构建议)
6. [横切关注点](#6-横切关注点)

---

## 1. 后端框架选型论证

### 1.1 候选框架对比

| 维度 | FastAPI | Django + DRF | Flask |
|------|---------|-------------|-------|
| **类型安全** | Pydantic v2 强类型校验，请求/响应自动验证 | Django Serializer 提供校验，但运行时类型较弱 | 无内建，需 flask-pydantic 等扩展 |
| **异步支持** | 原生 `async/await`，ASGI 原生 | Django 4.x ASGI 支持，但 ORM 仍以同步为主 | Flask 2.x 支持 async view，但生态同步为主 |
| **API 文档** | 自动生成 OpenAPI 3.1 + Swagger UI / ReDoc | 需 drf-spectacular 第三方库 | 需 flask-restx / flasgger |
| **ORM** | SQLAlchemy 2.0（可选 async） | Django ORM（成熟但绑定框架） | SQLAlchemy（需自行集成） |
| **性能** | Starlette + uvicorn，基准性能最优 | 中等 | 中等 |
| **学习曲线** | 中等（Python 类型注解 + Pydantic） | 较高（约定多、概念多） | 低（但项目大了需自行约定） |
| **生态成熟度** | 成长中，核心生态完善 | 最成熟（admin/auth/ORM 一站式） | 成熟但分散 |
| **定时任务** | 需集成 Celery / APScheduler | 无内建，需 django-celery-beat | 需集成 APScheduler / Celery |
| **Admin 后台** | 无内建（需自建或用 SQLAdmin） | Django Admin 开箱即用 | 无 |
| **适合场景** | API 优先、微服务、高并发 IO | 全栈 Web、CMS、内容管理 | 轻量微服务、原型 |

### 1.2 选型分析

**排除 Flask 的理由**：Flask 的"自由"在本项目中是劣势。项目有三个子系统、七张核心表、定时任务、权限分层——这些都需要框架级约定来保证一致性。Flask 缺乏内建的类型校验、ORM 集成和 API 文档，每个决策都要从头搭，对团队协作和代码可维护性不利。

**Django 的吸引力**：Django Admin 可以直接作为后管系统的快速原型，Django ORM 成熟稳定，生态最完善。对于一个 Java 工程师来说，Django 的"约定优于配置"理念与 Spring Boot 有相似之处。

**最终选择 FastAPI 的核心理由**：

1. **类型安全对齐用户技术审美**：用户是 Java/Spring Boot 工程师，习惯强类型、编译期检查。FastAPI + Pydantic v2 在 Python 生态中最接近这一体验——请求体、响应体、查询参数都有类型约束，类型不匹配会在请求入口即被拦截，而非在业务逻辑深处抛 `KeyError`。这与 MyBatis 的 `<resultMap>` 类型映射理念一致。

2. **异步原生支持，适配业务并发场景**：核心业务场景中，"小鬼领取勾魂任务"是典型的并发竞争点——多个小鬼可能同时领取同一个任务。FastAPI 的 `async/await` 配合数据库行锁（`SELECT ... FOR UPDATE`）可以更自然地处理这类场景，且在 IO 密集场景下吞吐量显著优于同步框架。

3. **自动 API 文档降低三端协作成本**：三个子系统各自有独立的 API 集合，FastAPI 自动生成 OpenAPI 3.1 规范和 Swagger UI，前端开发人员可以直接在 `/docs` 查看接口定义、在线调试，减少沟通成本。这在三端并行开发时尤为关键。

4. **SQLAlchemy 2.0 提供结构化数据访问**：SQLAlchemy 2.0 的 `Mapped` / `mapped_column` 声明式语法，对习惯 JPA/MyBatis 的工程师来说学习成本极低，且支持完整的类型推断。配合 Alembic 做数据库迁移，形成完整的 schema 管理链路。

5. **架构分层清晰，可维护性强**：FastAPI 不强制项目结构，但配合 Repository-Service-Router 三层架构，可以建立与 Spring Boot Controller-Service-Dao 相同的心智模型，降低用户认知成本。

> **决策记录**：详见 [ADR-001: 后端框架选型](./adr/ADR-001-backend-framework.md)

### 1.3 技术风险与缓解

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| FastAPI 无内建 Admin 后台 | 后管系统需完全自建前端 | React + Ant Design Pro 自建管理后台，ProTable/ProForm 组件可快速搭建 CRUD 页面 |
| SQLAlchemy 2.0 async 生态尚在成熟 | 部分扩展可能不完全兼容 async | 核心场景使用 async，复杂查询降级为同步 Session；alembic 迁移使用同步连接 |
| Celery + FastAPI 集成复杂度 | 需要管理两个进程 | Docker Compose 统一编排，开发环境提供热重载配置 |

---

## 2. 整体架构图

### 2.1 系统架构总览

```
                          ┌─────────────────────────────┐
                          │       用户 / 浏览器          │
                          └──────────┬──────────────────┘
                                     │ HTTPS
                          ┌──────────▼──────────────────┐
                          │     Nginx (反向代理/SSL)     │
                          │   静态资源 + API 路由分发      │
                          └──────┬────────┬────────┬─────┘
                                 │        │        │
                    ┌────────────┘        │        └────────────┐
                    │                     │                     │
             ┌──────▼──────┐      ┌───────▼──────┐      ┌───────▼──────┐
             │  人生系统 SPA │      │  小鬼系统 SPA │      │  后管系统 SPA │
             │  (React)     │      │  (React)     │      │  (React)     │
             │  /life/*     │      │  /ghost/*    │      │  /admin/*    │
             └──────┬───────┘      └───────┬──────┘      └───────┬──────┘
                    │                      │                     │
                    └──────────┬───────────┘─────────────────────┘
                               │  REST API (JSON)
                    ┌──────────▼──────────────────────────────────┐
                    │           FastAPI Backend (:8000)           │
                    │  ┌────────────────────────────────────────┐ │
                    │  │            API 路由层 (Router)          │ │
                    │  │  /api/life/*  │ /api/ghost/* │ /api/admin/* │
                    │  └──────────────────┬─────────────────────┘ │
                    │  ┌──────────────────▼─────────────────────┐ │
                    │  │           业务逻辑层 (Service)          │ │
                    │  │  LifeService │ GhostService │ AdminService │
                    │  │  IdentityService │ TaskService          │ │
                    │  └──────────────────┬─────────────────────┘ │
                    │  ┌──────────────────▼─────────────────────┐ │
                    │  │           数据访问层 (Repository)       │ │
                    │  │  SQLAlchemy 2.0 ORM (async Session)    │ │
                    │  └──────────────────┬─────────────────────┘ │
                    └─────────────────────┼───────────────────────┘
                                          │
                    ┌─────────────────────┼───────────────────────┐
                    │                     │                       │
             ┌──────▼──────┐      ┌───────▼──────┐       ┌───────▼──────┐
             │  MySQL 8.0  │      │  Redis 7.x   │       │   Celery     │
             │  (主数据)    │      │ (缓存/会话/   │       │  Worker +    │
             │             │      │  任务队列)    │◄──────┤  Beat 定时   │
             └─────────────┘      └──────────────┘       └──────────────┘
```

### 2.2 请求流转说明

| 阶段 | 组件 | 职责 |
|------|------|------|
| 1. 接入层 | Nginx | TLS 终止、静态资源服务（SPA 构建产物）、API 反向代理到 FastAPI |
| 2. 前端层 | React SPA × 3 | 三端独立 SPA，各自路由，通过 Axios 调用后端 REST API |
| 3. API 层 | FastAPI Router | 请求参数校验（Pydantic）、JWT 认证、权限检查、路由分发 |
| 4. 业务层 | Service | 业务逻辑编排、事务管理、跨表操作、领域规则执行 |
| 5. 数据层 | Repository + SQLAlchemy | 数据库 CRUD、查询构建、ORM 映射 |
| 6. 异步层 | Celery Worker + Beat | 寿命每日衰减、勾魂任务自动生成、异步通知 |
| 7. 缓存层 | Redis | JWT Token 黑名单、会话缓存、Celery Broker、分布式锁 |

### 2.3 定时任务流转

```
Celery Beat (每日 00:00)
    │
    ▼
触发 lifespan_decay_task
    │
    ├──► 获取 Redis 分布式锁 (lifespan:decay:{date})  ──► 锁已被持有？─► 跳过（幂等）
    │
    ├──► 锁获取成功
    │       │
    │       ▼
    │   BEGIN TRANSACTION
    │       │
    │       ├── 查询所有 status=active 且 lifespan > 0 的用户
    │       ├── 批量 UPDATE lifespan = lifespan - 1
    │       ├── 写入 lifespan_log（change_type=daily_decay）
    │       ├── 检测 lifespan = 0 的用户 ──► 生成 soul_harvest_task (status=pending)
    │       │
    │   COMMIT TRANSACTION
    │       │
    │       ▼
    │   释放分布式锁
    │
    └──► 任务完成，记录执行日志
```

---

## 3. 项目目录结构

### 3.1 Python 后端目录结构

```
yama-backend/
├── app/
│   ├── __init__.py
│   ├── main.py                        # FastAPI 应用入口，挂载路由/中间件/异常处理
│   │
│   ├── core/                          # 核心基础设施
│   │   ├── __init__.py
│   │   ├── config.py                  # 配置管理（pydantic-settings，从 .env 读取）
│   │   ├── database.py                # AsyncEngine + AsyncSession 工厂
│   │   ├── redis.py                   # Redis 异步连接池
│   │   ├── security.py                # JWT 签发/验证 + bcrypt 密码哈希
│   │   ├── exceptions.py              # 业务异常定义（BizError 基类）
│   │   └── exception_handlers.py      # 全局异常处理器（统一错误响应格式）
│   │
│   ├── models/                        # SQLAlchemy ORM 模型（对应数据库表）
│   │   ├── __init__.py
│   │   ├── base.py                    # DeclarativeBase + 公共 Mixin（TimestampMixin）
│   │   ├── user_life.py               # 人生系统用户表
│   │   ├── ghost.py                   # 小鬼表
│   │   ├── soul_harvest_task.py       # 勾魂任务表
│   │   ├── admin_user.py              # 后台用户表
│   │   ├── lifespan_log.py            # 寿命变更日志表
│   │   ├── merit_log.py               # 功德变更日志表
│   │   └── identity_config.py         # 身份配置表
│   │
│   ├── schemas/                       # Pydantic 请求/响应模型（API 契约）
│   │   ├── __init__.py
│   │   ├── common.py                  # 通用响应包装（ApiResponse<T>）、分页结构
│   │   ├── life.py                    # 人生系统接口的请求/响应 Schema
│   │   ├── ghost.py                   # 小鬼系统接口的请求/响应 Schema
│   │   ├── admin.py                   # 后管系统接口的请求/响应 Schema
│   │   └── auth.py                    # 登录/Token 相关 Schema
│   │
│   ├── api/                           # API 路由层
│   │   ├── __init__.py
│   │   ├── deps.py                    # 公共依赖（get_db, get_current_user, require_role）
│   │   └── v1/
│   │       ├── __init__.py            # APIRouter 聚合
│   │       ├── life.py                # /api/life/* 路由
│   │       ├── ghost.py               # /api/ghost/* 路由
│   │       └── admin.py               # /api/admin/* 路由
│   │
│   ├── services/                      # 业务逻辑层
│   │   ├── __init__.py
│   │   ├── life_service.py            # 注册、查询寿命、个人信息
│   │   ├── ghost_service.py           # 登录、任务领取/完成、功德查询
│   │   ├── admin_service.py           # 用户管理、寿命/功德调整、日志查询
│   │   ├── task_service.py            # 勾魂任务生命周期管理
│   │   └── identity_service.py        # 随机身份生成（概率分布 + 唯一性保证）
│   │
│   ├── repositories/                  # 数据访问层
│   │   ├── __init__.py
│   │   ├── base.py                    # BaseRepository 泛型基类（CRUD 模板）
│   │   ├── user_life_repo.py
│   │   ├── ghost_repo.py
│   │   ├── task_repo.py
│   │   ├── admin_repo.py
│   │   ├── lifespan_log_repo.py
│   │   └── merit_log_repo.py
│   │
│   └── tasks/                         # Celery 异步/定时任务
│       ├── __init__.py
│       ├── celery_app.py              # Celery 实例配置 + Beat 调度表
│       ├── lifespan_task.py           # 寿命每日衰减任务
│       └── task_generator.py          # 寿命归零 → 生成勾魂任务
│
├── alembic/                           # 数据库迁移（Alembic）
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 0001_initial.py            # 初始迁移（建表）
│
├── tests/                             # 测试
│   ├── __init__.py
│   ├── conftest.py                    # pytest fixtures（测试数据库、客户端）
│   ├── test_life/
│   │   ├── test_register.py
│   │   └── test_lifespan.py
│   ├── test_ghost/
│   │   ├── test_login.py
│   │   ├── test_claim_task.py
│   │   └── test_complete_task.py
│   ├── test_admin/
│   │   └── test_adjust_lifespan.py
│   └── test_tasks/
│       └── test_lifespan_decay.py
│
├── scripts/                           # 运维脚本
│   ├── init_db.py                     # 初始化数据库 + 种子数据
│   └── seed_identity_config.py        # 写入身份配置
│
├── alembic.ini                        # Alembic 配置
├── pyproject.toml                     # Python 项目配置（依赖/工具链）
├── .env.example                       # 环境变量模板
├── Dockerfile                         # 后端镜像构建
├── docker-compose.yml                 # 本地开发编排（MySQL + Redis + API + Worker）
└── README.md
```

### 3.2 React 前端目录结构（pnpm Monorepo）

```
yama-frontend/
├── packages/
│   ├── shared/                        # 三端共享包
│   │   ├── src/
│   │   │   ├── types/                 # TypeScript 类型定义（与后端 Schema 对齐）
│   │   │   │   ├── life.ts
│   │   │   │   ├── ghost.ts
│   │   │   │   ├── admin.ts
│   │   │   │   └── common.ts
│   │   │   ├── api/                   # API 客户端（Axios 封装）
│   │   │   │   ├── client.ts          # Axios 实例 + 拦截器
│   │   │   │   ├── life.ts
│   │   │   │   ├── ghost.ts
│   │   │   │   └── admin.ts
│   │   │   ├── hooks/                 # 共享 React Hooks
│   │   │   │   ├── useAuth.ts
│   │   │   │   └── usePagination.ts
│   │   │   └── utils/                 # 工具函数
│   │   │       ├── format.ts
│   │   │       └── constants.ts
│   │   ├── package.json
│   │   └── tsconfig.json
│   │
│   ├── life-app/                      # 人生系统
│   │   ├── src/
│   │   │   ├── main.tsx               # 入口
│   │   │   ├── App.tsx                # 路由定义
│   │   │   ├── pages/
│   │   │   │   ├── Register.tsx       # 注册页
│   │   │   │   ├── Lifespan.tsx       # 寿命查看
│   │   │   │   └── Profile.tsx        # 个人信息
│   │   │   ├── components/
│   │   │   │   └── IdentityCard.tsx   # 身份卡片组件
│   │   │   └── store/
│   │   │       └── authStore.ts       # Zustand 认证状态
│   │   ├── index.html
│   │   ├── vite.config.ts
│   │   ├── package.json
│   │   └── tsconfig.json
│   │
│   ├── ghost-app/                     # 小鬼系统
│   │   ├── src/
│   │   │   ├── main.tsx
│   │   │   ├── App.tsx
│   │   │   ├── pages/
│   │   │   │   ├── Login.tsx
│   │   │   │   ├── TaskList.tsx       # 待领取任务列表
│   │   │   │   ├── MyTasks.tsx        # 我的任务
│   │   │   │   └── Merit.tsx          # 功德面板
│   │   │   ├── components/
│   │   │   │   └── TaskCard.tsx
│   │   │   └── store/
│   │   │       ├── authStore.ts
│   │   │       └── taskStore.ts
│   │   └── ...
│   │
│   └── admin-app/                     # 后管系统
│       ├── src/
│       │   ├── main.tsx
│       │   ├── App.tsx
│       │   ├── layouts/
│       │   │   └── AdminLayout.tsx    # 侧边栏布局
│       │   ├── pages/
│       │   │   ├── Login.tsx
│       │   │   ├── UserList.tsx       # 用户管理（含筛选）
│       │   │   ├── TaskList.tsx       # 勾魂任务管理
│       │   │   ├── GhostList.tsx      # 小鬼管理
│       │   │   ├── GhostDetail.tsx    # 小鬼详情
│       │   │   ├── LifespanLog.tsx    # 寿命变更日志
│       │   │   ├── MeritLog.tsx       # 功德变更日志
│       │   │   └── Dashboard.tsx      # 数据看板
│       │   ├── components/
│       │   │   ├── UserTable.tsx
│       │   │   └── LogTable.tsx
│       │   └── store/
│       │       └── authStore.ts
│       └── ...
│
├── pnpm-workspace.yaml                # Monorepo 工作区配置
├── turbo.json                         # Turborepo 构建编排
├── package.json                       # 根 package.json
└── .npmrc
```

### 3.3 分层架构说明

后端采用 **Router → Service → Repository** 三层架构，与 Spring Boot 的 Controller-Service-Dao 心智模型一致：

| 层 | 职责 | 规则 |
|----|------|------|
| **Router (api/)** | 接收 HTTP 请求、参数校验、认证授权、调用 Service、返回响应 | 不含业务逻辑；不直接操作数据库 |
| **Service (services/)** | 业务逻辑编排、事务管理、领域规则、跨 Repository 协作 | 不含 HTTP 概念（不引用 Request/Response）；事务在此层管理 |
| **Repository (repositories/)** | 数据库 CRUD、查询构建、ORM 映射 | 不含业务逻辑；只暴露数据操作接口 |

---

## 4. 技术栈清单

### 4.1 后端技术栈

| 组件 | 版本建议 | 用途 | 选型理由 |
|------|---------|------|---------|
| Python | 3.12+ | 运行时 | 性能提升（CPython 优化）、match 语法、类型系统完善 |
| FastAPI | 0.111+ | Web 框架 | 异步原生、类型安全、自动 OpenAPI 文档 |
| Uvicorn | 0.30+ | ASGI 服务器 | FastAPI 官方推荐，性能优秀 |
| SQLAlchemy | 2.0+ | ORM | 声明式类型映射、async 支持、成熟稳定 |
| aiomysql | 0.2+ | MySQL 异步驱动 | 配合 SQLAlchemy async，纯 Python 实现 |
| Pydantic | 2.7+ | 数据校验/序列化 | v2 性能大幅提升（Rust 核心），类型推断完善 |
| pydantic-settings | 2.3+ | 配置管理 | 从 .env 读取配置，类型安全 |
| Alembic | 1.13+ | 数据库迁移 | SQLAlchemy 官方迁移工具 |
| Celery | 5.4+ | 异步任务/定时任务 | 分布式任务队列，支持定时调度（Beat） |
| redis (py) | 5.0+ | Redis 客户端 | async 支持，连接池管理 |
| passlib[bcrypt] | 1.7+ | 密码哈希 | bcrypt 算法，业界标准 |
| python-jose[cryptography] | 3.3+ | JWT 签发/验证 | 支持 RS256/HS256，生态成熟 |
| pytest | 8.0+ | 测试框架 | 配合 pytest-asyncio 支持 async 测试 |
| httpx | 0.27+ | 测试客户端 | 配合 FastAPI TestClient 使用 |

### 4.2 前端技术栈

| 组件 | 版本建议 | 用途 | 选型理由 |
|------|---------|------|---------|
| React | 18.3+ | UI 框架 | 生态成熟，Hooks API 完善 |
| TypeScript | 5.4+ | 类型系统 | 静态类型检查，与后端 Pydantic Schema 对齐 |
| Vite | 5.3+ | 构建工具 | 极速 HMR，ESM 原生支持 |
| React Router | 6.24+ | 路由管理 | React 生态标准路由方案 |
| Zustand | 4.5+ | 状态管理 | 轻量、TypeScript 友好、无 Provider 嵌套 |
| TanStack Query | 5.40+ | 服务端状态管理 | 缓存、重试、乐观更新，减少手写 loading/error 状态 |
| Ant Design | 5.19+ | 组件库 | 企业级 UI 组件，ProTable/ProForm 适配后管场景 |
| Axios | 1.7+ | HTTP 客户端 | 拦截器机制统一处理 Token/错误 |
| dayjs | 1.11+ | 日期处理 | 轻量，API 与 moment.js 兼容 |
| pnpm | 9.0+ | 包管理器 | Monorepo 友好，磁盘占用小 |
| Turborepo | 2.0+ | Monorepo 构建编排 | 增量构建、并行任务、远程缓存 |

### 4.3 基础设施

| 组件 | 版本建议 | 用途 |
|------|---------|------|
| MySQL | 8.0+ | 主数据存储（窗口函数、CTE、JSON 类型支持） |
| Redis | 7.2+ | 缓存/会话/Celery Broker/分布式锁 |
| Nginx | 1.25+ | 反向代理、静态资源服务、SSL 终止 |
| Docker | 24.0+ | 容器化 |
| Docker Compose | 2.27+ | 多容器编排（开发环境） |

---

## 5. 部署架构建议

### 5.1 开发环境（本地）

```
docker-compose.yml 编排：
├── mysql        (port 3306)  — 持久化卷
├── redis        (port 6379)  — 持久化卷
├── api           (port 8000)  — 挂载源码，uvicorn --reload
├── celery-worker              — 挂载源码
├── celery-beat                — 挂载源码
├── life-app     (port 3001)  — vite dev server
├── ghost-app    (port 3002)  — vite dev server
└── admin-app    (port 3003)  — vite dev server
```

### 5.2 生产环境（单机部署 — MVP 阶段）

```
                    ┌─────────────────┐
                    │   Cloud / VPS   │
                    │  ┌───────────┐  │
           HTTPS ──►│  │  Nginx    │  │
                    │  └─────┬─────┘  │
                    │        │        │
                    │  ┌─────▼─────┐  │
                    │  │ FastAPI   │  │  ← uvicorn (2 workers)
                    │  │ :8000     │  │
                    │  └─────┬─────┘  │
                    │        │        │
                    │  ┌─────▼─────┐  │
                    │  │  MySQL    │  │
                    │  └───────────┘  │
                    │  ┌───────────┐  │
                    │  │  Redis    │  │
                    │  └───────────┘  │
                    │  ┌───────────┐  │
                    │  │  Celery   │  │  ← worker + beat
                    │  └───────────┘  │
                    └─────────────────┘
```

### 5.3 生产环境（扩展阶段 — 未来演进）

当用户量增长时，可平滑演进为多节点部署：

```
                    ┌──────────────────┐
                    │  Load Balancer   │
                    └──┬─────┬─────┬───┘
                       │     │     │
                ┌──────▼┐ ┌──▼──┐ ┌▼──────┐
                │ API 1 │ │API 2│ │ API 3 │   ← 水平扩展
                └───┬───┘ └──┬──┘ └───┬───┘
                    └────────┼─────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
       ┌──────▼──────┐ ┌────▼────┐ ┌───────▼───────┐
       │ MySQL Master│ │ Redis   │ │ Celery Worker │
       │ + Replica   │ │ Cluster │ │ (多实例)       │
       └─────────────┘ └─────────┘ └───────────────┘
```

**扩展要点**：
- API 层无状态（JWT），可直接水平扩展
- MySQL 读写分离（Master 写 + Replica 读）
- Redis 可升级为 Cluster 模式
- Celery Worker 多实例，Beat 单实例（防重复执行需分布式锁）
- 静态资源上 CDN

### 5.4 容器化策略

```dockerfile
# 后端 Dockerfile（多阶段构建）
FROM python:3.12-slim AS builder
WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir uv && uv pip install --system .

FROM python:3.12-slim AS runtime
WORKDIR /app
COPY --from=builder /usr/local/lib/python3.12/site-packages /usr/local/lib/python3.12/site-packages
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
```

---

## 6. 横切关注点

### 6.1 认证与授权

| 端 | 认证方式 | Token 存储 | 权限模型 |
|----|---------|-----------|---------|
| 人生系统 | 注册后签发 JWT | localStorage | 无角色区分（仅本人数据） |
| 小鬼系统 | 账密登录签发 JWT | localStorage | 仅本人数据（任务领取人 = 本人） |
| 后管系统 | 账密登录签发 JWT | localStorage | 阎王（超管）/ 判官（普通角色） |

**JWT 设计**：
- 算法：HS256（MVP 阶段），可升级 RS256（多服务时）
- Payload：`{ sub, role, exp, iat, type }`
- 过期时间：Access Token 2h，Refresh Token 7d
- 黑名单：Redis 存储（用户登出 / 管理员强制下线时写入）

### 6.2 统一响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": { ... },
  "timestamp": "2026-07-10T15:32:37Z"
}
```

错误响应：
```json
{
  "code": 40001,
  "message": "参数校验失败：lifespan 不能为负数",
  "data": null,
  "timestamp": "2026-07-10T15:32:37Z"
}
```

错误码规划：

| 范围 | 含义 |
|------|------|
| 0 | 成功 |
| 40001-40099 | 参数校验错误 |
| 40101-40199 | 认证错误（未登录/Token 过期） |
| 40301-40399 | 授权错误（权限不足） |
| 40401-40499 | 资源不存在 |
| 40901-40999 | 业务冲突（如任务已被领取） |
| 50001-50099 | 服务器内部错误 |

### 6.3 日志策略

| 日志类型 | 内容 | 存储位置 |
|---------|------|---------|
| 访问日志 | 请求方法、路径、状态码、耗时、IP | Nginx access.log + 应用日志 |
| 业务日志 | 寿命变更、功德变更、任务状态流转 | lifespan_log / merit_log（数据库） |
| 错误日志 | 异常堆栈、上下文信息 | 应用日志文件（按天轮转） |
| 任务日志 | Celery 任务执行记录、耗时、结果 | Celery + 应用日志 |

### 6.4 数据一致性策略

| 场景 | 策略 |
|------|------|
| 寿命衰减 + 日志记录 | 同一事务内完成（原子性） |
| 勾魂任务领取 | `SELECT ... FOR UPDATE` 行锁 + 状态校验 |
| 寿命归零 + 任务生成 | 同一事务内完成 |
| 功德奖励发放 | 任务完成 + 功德增加 + 日志记录，同一事务 |
| 管理员调整寿命/功德 | 更新值 + 写日志，同一事务 |

---

> **下一步**：本文档为技术架构初稿，待设计团队确认游戏规则细节后，可能需要调整身份生成概率分布、任务奖励规则等参数化设计。