# ADR-001: 后端框架选型

> **状态**: 已决定  
> **日期**: 2026-07-10  
> **决策者**: 程基岩（engineering-lead）

---

## 上下文

阎王生死簿管理系统包含三个子系统（人生系统、小鬼系统、后管系统），需选择 Python Web 框架作为后端基础。用户技术背景为 Java/Spring Boot 工程师，偏好结构化表达、强类型、严谨的后端工程实践。

### 约束条件

1. **技术栈固定**：用户已指定 Python 后端 + React 前端 + MySQL 数据库
2. **三端 API**：需为三个子系统提供独立的 RESTful API 集合
3. **定时任务**：每日寿命衰减任务，需保证并发安全和幂等性
4. **数据一致性**：勾魂任务领取存在并发竞争，需行锁支持
5. **用户审美**：Java 工程师偏好强类型、结构化分层、可测试性

### 候选方案

| 方案 | 框架 | 核心特征 |
|------|------|---------|
| A | FastAPI | 异步原生、Pydantic 类型安全、自动 OpenAPI 文档 |
| B | Django + DRF | 全栈框架、Django Admin、成熟 ORM、同步为主 |
| C | Flask | 轻量灵活、生态分散、需大量自行集成 |

---

## 决策

**选择方案 A：FastAPI**

配合 SQLAlchemy 2.0（async）作为 ORM，Alembic 做数据库迁移，Celery + Redis 处理定时任务。

---

## 理由

### 1. 类型安全 — 对齐用户技术审美

用户是 Java/Spring Boot 工程师，习惯编译期类型检查和 MyBatis 的 `<resultMap>` 类型映射。FastAPI + Pydantic v2 在 Python 生态中最接近这一体验：

```python
# 请求体自动校验 — 类型不匹配在入口即被拦截
class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=20)
    password: str = Field(min_length=6, max_length=64)

# 响应体类型约束 — OpenAPI 文档自动反映
class RegisterResponse(BaseModel):
    user_id: int
    identity_type: int
    lifespan: int
    merit: int = 0
```

Django Serializer 也提供校验，但运行时类型推断弱于 Pydantic，IDE 支持不如 FastAPI 完善。Flask 无内建方案。

### 2. 异步原生 — 适配并发竞争场景

核心业务"小鬼领取勾魂任务"是典型的并发竞争点。FastAPI 的 `async/await` 配合 SQLAlchemy 2.0 async Session + MySQL `SELECT ... FOR UPDATE` 行锁，可以自然地处理：

```python
async def claim_task(db: AsyncSession, task_id: int, ghost_id: int):
    # 行锁防止并发领取同一任务
    result = await db.execute(
        select(SoulHarvestTask)
        .where(SoulHarvestTask.id == task_id, SoulHarvestTask.status == "pending")
        .with_for_update()  # SELECT ... FOR UPDATE
    )
    task = result.scalar_one_or_none()
    if task is None:
        raise BizError(40901, "任务不存在或已被领取")
    task.status = "claimed"
    task.ghost_id = ghost_id
    task.claimed_at = datetime.utcnow()
    await db.commit()
```

Django 4.x 虽然支持 ASGI，但 Django ORM 仍以同步为主，async ORM 支持不成熟。Flask async 支持更弱。

### 3. 自动 API 文档 — 降低三端协作成本

三个子系统各自有独立的 API 集合（人生系统 3 个接口、小鬼系统 5 个接口、后管系统 9 个接口）。FastAPI 自动生成 OpenAPI 3.1 规范 + Swagger UI（`/docs`）+ ReDoc（`/redoc`），前端开发人员可直接在线查看接口定义、参数类型、错误码，甚至在线调试。这在三端并行开发时显著减少沟通成本。

Django 需引入 `drf-spectacular` 第三方库才能实现类似效果，且配置较繁琐。Flask 需 `flask-restx` 或 `flasgger`，文档质量不如 FastAPI 原生方案。

### 4. SQLAlchemy 2.0 — 结构化数据访问

SQLAlchemy 2.0 的 `Mapped` / `mapped_column` 声明式语法，对习惯 JPA/MyBatis 的工程师来说学习成本极低：

```python
class UserLife(Base):
    __tablename__ = "user_life"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    identity_type: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    lifespan: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # ...
```

这与 Java 的 `@Entity` + `@Column` 注解风格高度一致。配合 Alembic 迁移工具，形成完整的 schema 版本管理链路，类似 Flyway/Liquibase。

Django ORM 虽然成熟，但与 Django 框架深度绑定，迁移到其他框架时无法复用。SQLAlchemy 是独立 ORM，可移植性更好。

### 5. 架构分层 — 与 Spring Boot 心智模型一致

FastAPI 不强制项目结构，但采用 Repository-Service-Router 三层架构后，与 Spring Boot 的 Controller-Service-Dao 完全对应：

| Spring Boot | FastAPI 项目 | 职责 |
|-------------|-------------|------|
| `@RestController` | `api/v1/life.py` | HTTP 路由、参数校验 |
| `@Service` | `services/life_service.py` | 业务逻辑、事务管理 |
| `@Repository` / Mapper | `repositories/user_life_repo.py` | 数据库 CRUD |
| `@Entity` | `models/user_life.py` | ORM 模型 |
| `DTO` / `VO` | `schemas/life.py` | 请求/响应数据结构 |

用户无需学习新的架构理念，只需将 Java 概念映射到 Python 对应物。

---

## 后果

### 正面后果

1. **开发效率高**：Pydantic 自动校验 + 自动文档，减少样板代码
2. **类型安全**：IDE 自动补全和类型检查覆盖率高（配合 mypy/pyright）
3. **性能优秀**：异步 IO 在并发请求场景下吞吐量优于同步框架
4. **可测试性好**：依赖注入系统使 mock 和测试隔离简单
5. **前端协作顺畅**：Swagger UI 即用，减少接口沟通成本

### 负面后果

1. **无内建 Admin 后台**：后管系统需完全自建前端。缓解：React + Ant Design Pro 的 ProTable/ProForm 组件可快速搭建 CRUD 页面，开发量可控。
2. **SQLAlchemy 2.0 async 生态仍在成熟**：部分高级查询在 async 模式下可能有坑。缓解：复杂查询降级为同步 Session（FastAPI 支持混用 async/sync 依赖）。
3. **需管理多进程**：FastAPI + Celery Worker + Celery Beat 三个进程。缓解：Docker Compose 统一编排，生产环境用 supervisor/systemd 管理。
4. **FastAPI 生态不如 Django 丰富**：部分 Django 开箱即用的功能（如 admin、auth、permissions）需自行实现或引入第三方库。

### 中性后果

1. **团队需学习 Pydantic v2 和 SQLAlchemy 2.0**：这两个库近期有重大版本升级，API 变化较大。但学习曲线平缓，且新 API 设计更现代、更类型安全。
2. **项目结构需自行约定**：FastAPI 不像 Django 有强约定。但这对有 Spring Boot 经验的工程师来说是优势——可以按自己的架构审美组织代码。

---

## 备选方案评估

### 方案 B：Django + DRF

**优势**：
- Django Admin 可直接作为后管系统快速原型
- Django ORM 成熟稳定，迁移工具内建
- 生态最完善，第三方包丰富
- "约定优于配置"理念与 Spring Boot 相似

**劣势**：
- Django ORM async 支持不成熟，并发竞争场景需降级为同步
- DRF 的 Serializer 虽提供校验，但类型推断和 IDE 支持不如 Pydantic
- API 文档需第三方库 `drf-spectacular`，配置繁琐
- 框架较重，引入了大量项目不需要的功能（模板引擎、Form、Admin 的 ORM 耦合等）
- Django ORM 与框架绑定，未来迁移成本高

**结论**：如果后管系统高度依赖 Django Admin 的开箱即用能力，Django 是合理选择。但本项目后管系统需要自定义的 UI 交互（如寿命/功德调整的审批流程、任务管理看板），Django Admin 的定制成本不比自建 React 前端低。

### 方案 C：Flask

**优势**：
- 轻量、灵活、学习成本低
- 适合快速原型

**劣势**：
- 无内建 ORM、类型校验、API 文档，每个组件都需自行选型和集成
- 项目结构完全自由，对团队协作和代码一致性不利
- 异步支持弱于 FastAPI
- 生态分散，不同扩展之间可能存在兼容性问题

**结论**：Flask 的"自由"在本项目中是劣势。三个子系统、七张核心表、定时任务、权限分层——这些都需要框架级约定来保证一致性。

---

## 相关文档

- [技术架构文档](../01-tech-architecture.md)
- [ADR-002: 定时任务方案](./ADR-002-scheduler.md)
- [ADR-003: 身份随机生成策略](./ADR-003-identity-generation.md)