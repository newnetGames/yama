# 阎王生死簿管理系统 — 数据库设计

> **版本**: v1.0  
> **作者**: 程基岩（engineering-lead）  
> **日期**: 2026-07-10  
> **数据库**: MySQL 8.0+  
> **字符集**: utf8mb4 / utf8mb4_unicode_ci

---

## 目录

1. [ER 关系总览](#1-er-关系总览)
2. [建表 DDL](#2-建表-ddl)
3. [索引设计说明](#3-索引设计说明)
4. [事务边界说明](#4-事务边界说明)
5. [种子数据](#5-种子数据)

---

## 1. ER 关系总览

### 1.1 实体关系图

```
┌─────────────────┐       ┌──────────────────────┐       ┌─────────────────┐
│   identity_config│       │      user_life        │       │    admin_user    │
│─────────────────│       │──────────────────────│       │─────────────────│
│ identity_type PK │◄─────│ identity_type (FK逻辑) │       │ id PK            │
│ lifespan_min     │       │ id PK                 │       │ username UK      │
│ lifespan_max     │       │ username UK           │       │ password_hash    │
│ probability_weight│      │ password_hash         │       │ role             │
│ description      │       │ identity_type         │       │ status           │
└─────────────────┘       │ lifespan              │       │ created_at       │
                          │ merit                 │       └─────────────────┘
                          │ status                │
                          │ created_at            │       ┌─────────────────┐
                          │ updated_at            │       │     ghost        │
                          └──────────┬───────────┘       │─────────────────│
                                     │                    │ id PK            │
                                     │ 1                  │ ghost_name UK    │
                                     │                    │ password_hash    │
                                     │ N                  │ total_merit      │
                          ┌──────────▼───────────┐       │ level            │
                          │  soul_harvest_task    │       │ status           │
                          │──────────────────────│       │ created_at       │
                          │ id PK                 │       └────────┬────────┘
                          │ user_id (FK逻辑) ─────│──► user_life      │
                          │ status                │       1          │
                          │ ghost_id (FK逻辑) ────│──► ghost         │ N
                          │ created_at            │       (领取任务)    │
                          │ claimed_at            │                  │
                          │ completed_at          │       ┌──────────▼────────┐
                          └──────────────────────┘       │    merit_log      │
                                                         │───────────────────│
                          ┌──────────────────────┐       │ id PK             │
                          │     lifespan_log      │       │ target_type       │
                          │──────────────────────│       │ target_id ────────│──► user_life / ghost
                          │ id PK                 │       │ change_type       │
                          │ user_id (FK逻辑) ────│──► user_life             │ change_amount      │
                          │ change_type           │       │ operator_id ──────│──► admin_user (可为NULL)
                          │ change_amount         │       │ reason            │
                          │ operator_id (FK逻辑)─│──► admin_user             │ created_at         │
                          │ reason                │       └───────────────────┘
                          │ created_at            │
                          └──────────────────────┘
```

### 1.2 关系说明

| 关系 | 类型 | 说明 |
|------|------|------|
| identity_config → user_life | 1:N | 一个身份类型对应多个用户（逻辑外键，不建物理外键） |
| user_life → soul_harvest_task | 1:N | 一个用户可有多条勾魂任务（寿命归零可能多次） |
| ghost → soul_harvest_task | 1:N | 一个小鬼可领取多个任务 |
| user_life → lifespan_log | 1:N | 一个用户有多条寿命变更记录 |
| admin_user → lifespan_log | 1:N | 一个管理员可操作多次寿命调整（operator_id 可为 NULL，系统自动时） |
| user_life / ghost → merit_log | 1:N | 功德变更日志的 target 可以是用户或小鬼 |
| admin_user → merit_log | 1:N | 管理员操作功德变更（operator_id 可为 NULL） |

### 1.3 外键策略

**不使用物理外键约束**，改为逻辑外键（应用层保证引用完整性）。理由：

1. **性能**：物理外键在写入时需检查引用完整性，高并发写入时有性能开销
2. **灵活性**：便于分库分表（未来扩展），物理外键跨库无法使用
3. **数据迁移**：物理外键增加数据导入/迁移的复杂度
4. **补偿措施**：应用层 Repository 做引用完整性校验 + 数据库索引保证查询效率

> 这与 MyBatis 生态的常见实践一致——Java 后端项目通常不建物理外键，在 Service 层保证数据一致性。

---

## 2. 建表 DDL

### 2.0 数据库创建

```sql
CREATE DATABASE IF NOT EXISTS yama_db
    DEFAULT CHARACTER SET utf8mb4
    DEFAULT COLLATE utf8mb4_unicode_ci;

USE yama_db;
```

### 2.1 user_life — 人生系统用户表

```sql
CREATE TABLE user_life (
    id              BIGINT       UNSIGNED  NOT NULL  AUTO_INCREMENT  COMMENT '主键ID',
    username        VARCHAR(50)            NOT NULL                  COMMENT '用户名（唯一）',
    password_hash   VARCHAR(255)           NOT NULL                  COMMENT '密码哈希（bcrypt）',
    identity_type   TINYINT      UNSIGNED  NOT NULL                  COMMENT '身份类型：1=人类 2=动物 3=植物 4=微生物',
    lifespan        INT                    NOT NULL  DEFAULT 0       COMMENT '剩余寿命（每天减一）',
    merit           INT                    NOT NULL  DEFAULT 0       COMMENT '功德值',
    status          TINYINT      UNSIGNED  NOT NULL  DEFAULT 1       COMMENT '状态：1=活跃 2=待勾魂(寿命归零) 3=已死亡 4=封禁',
    created_at      DATETIME(3)            NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at      DATETIME(3)            NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',

    PRIMARY KEY (id),
    UNIQUE KEY uk_username (username),

    -- 业务查询索引
    INDEX idx_status_lifespan (status, lifespan)       COMMENT '寿命衰减任务：WHERE status=1 AND lifespan>0',
    INDEX idx_identity_type (identity_type)             COMMENT '按身份类型筛选',
    INDEX idx_status (status)                            COMMENT '按状态筛选',
    INDEX idx_created_at (created_at)                    COMMENT '按注册时间排序/筛选',

    -- 约束
    CONSTRAINT chk_identity_type CHECK (identity_type IN (1, 2, 3, 4)),
    CONSTRAINT chk_lifespan_nonneg CHECK (lifespan >= 0),
    CONSTRAINT chk_merit_nonneg CHECK (merit >= 0),
    CONSTRAINT chk_status_range CHECK (status IN (1, 2, 3, 4))

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='人生系统用户表';
```

**设计说明**：

| 设计点 | 决策 | 理由 |
|--------|------|------|
| 主键类型 | BIGINT UNSIGNED AUTO_INCREMENT | 足够大的ID空间，整数主键性能最优 |
| username | VARCHAR(50) + UNIQUE | 限制长度防止恶意超长用户名，唯一约束保证并发安全 |
| password_hash | VARCHAR(255) | bcrypt 哈希固定 60 字符，留余量给未来算法升级 |
| identity_type | TINYINT UNSIGNED | 4 种类型，TINYINT 足够，节省空间 |
| lifespan / merit | INT | 寿命最大 100000，INT 范围足够（21亿） |
| status | TINYINT UNSIGNED | 4 种状态，TINYINT 足够 |
| 时间字段 | DATETIME(3) | 毫秒精度，便于排查并发问题和精确排序 |
| idx_status_lifespan | 联合索引 | 寿命衰减任务核心查询：`WHERE status=1 AND lifespan>0`，联合索引避免回表后再过滤 |

### 2.2 ghost — 小鬼表

```sql
CREATE TABLE ghost (
    id              BIGINT       UNSIGNED  NOT NULL  AUTO_INCREMENT  COMMENT '主键ID',
    ghost_name      VARCHAR(50)            NOT NULL                  COMMENT '小鬼名（唯一）',
    password_hash   VARCHAR(255)           NOT NULL                  COMMENT '密码哈希（bcrypt）',
    total_merit     INT                    NOT NULL  DEFAULT 0       COMMENT '累计功德值',
    level           INT                    NOT NULL  DEFAULT 1       COMMENT '等级',
    status          TINYINT      UNSIGNED  NOT NULL  DEFAULT 1       COMMENT '状态：1=活跃 2=封禁',
    created_at      DATETIME(3)            NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',

    PRIMARY KEY (id),
    UNIQUE KEY uk_ghost_name (ghost_name),

    INDEX idx_status (status)                              COMMENT '按状态筛选',
    INDEX idx_total_merit (total_merit DESC)               COMMENT '功德排行榜：ORDER BY total_merit DESC',

    CONSTRAINT chk_ghost_status CHECK (status IN (1, 2)),
    CONSTRAINT chk_total_merit_nonneg CHECK (total_merit >= 0),
    CONSTRAINT chk_level_positive CHECK (level >= 1)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='小鬼表';
```

**设计说明**：
- `total_merit`：小鬼累计功德，完成勾魂任务时累加
- `level`：小鬼等级，可根据功德自动计算或手动设置（升级规则待设计团队确认）
- `idx_total_merit DESC`：功德排行榜查询优化，降序索引避免 filesort
- 小鬼表无 `updated_at`：小鬼的核心数据（功德、等级）通过 merit_log 追溯变更历史，不依赖 updated_at

### 2.3 soul_harvest_task — 勾魂任务表

```sql
CREATE TABLE soul_harvest_task (
    id              BIGINT       UNSIGNED  NOT NULL  AUTO_INCREMENT  COMMENT '主键ID',
    user_id         BIGINT       UNSIGNED  NOT NULL                  COMMENT '目标用户ID（关联user_life.id）',
    status          VARCHAR(20)            NOT NULL  DEFAULT 'pending' COMMENT '任务状态：pending=待领取 claimed=已领取 completed=已完成 failed=已失败',
    ghost_id        BIGINT       UNSIGNED  NULL     DEFAULT NULL     COMMENT '领取任务的小鬼ID（关联ghost.id）',
    merit_reward    INT                    NOT NULL  DEFAULT 10      COMMENT '任务功德奖励（完成时发放）',
    created_at      DATETIME(3)            NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) COMMENT '任务创建时间（寿命归零时）',
    claimed_at      DATETIME(3)            NULL     DEFAULT NULL     COMMENT '任务被领取的时间',
    completed_at    DATETIME(3)            NULL     DEFAULT NULL     COMMENT '任务完成的时间',

    PRIMARY KEY (id),

    -- 核心查询索引
    INDEX idx_status_created (status, created_at)         COMMENT '待领取任务列表：WHERE status=pending ORDER BY created_at',
    INDEX idx_user_id (user_id)                           COMMENT '查询某用户的勾魂任务',
    INDEX idx_ghost_id_status (ghost_id, status)          COMMENT '查询某小鬼的任务：WHERE ghost_id=? AND status IN (claimed,completed)',
    INDEX idx_status (status)                              COMMENT '任务统计/筛选',

    -- 约束
    CONSTRAINT chk_task_status CHECK (status IN ('pending', 'claimed', 'completed', 'failed')),
    CONSTRAINT chk_merit_reward_positive CHECK (merit_reward > 0),
    CONSTRAINT chk_ghost_id_consistency CHECK (
        (status = 'pending' AND ghost_id IS NULL) OR
        (status IN ('claimed', 'completed', 'failed') AND ghost_id IS NOT NULL)
    ) COMMENT 'pending状态不允许有ghost_id，非pending状态必须有ghost_id'

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='勾魂任务表';
```

**设计说明**：

| 设计点 | 决策 | 理由 |
|--------|------|------|
| status | VARCHAR(20) 而非 TINYINT | 状态语义清晰（pending/claimed/completed/failed），可读性优于数字编码。VARCHAR(20) 开销可忽略 |
| ghost_id | NULL DEFAULT NULL | pending 状态时 ghost_id 为 NULL，领取后赋值。CHECK 约束保证一致性 |
| merit_reward | INT DEFAULT 10 | 每个任务可配置不同功德奖励，默认 10。完成时发放给小鬼 |
| chk_ghost_id_consistency | CHECK 约束 | 数据库层面保证：pending → ghost_id IS NULL，非 pending → ghost_id IS NOT NULL |
| idx_status_created | 联合索引 | 小鬼查看待领取任务的核心查询：`WHERE status='pending' ORDER BY created_at` |
| idx_ghost_id_status | 联合索引 | 查询小鬼"我的任务"：`WHERE ghost_id=? AND status IN ('claimed','completed')` |

### 2.4 admin_user — 后台用户表

```sql
CREATE TABLE admin_user (
    id              BIGINT       UNSIGNED  NOT NULL  AUTO_INCREMENT  COMMENT '主键ID',
    username        VARCHAR(50)            NOT NULL                  COMMENT '管理员用户名（唯一）',
    password_hash   VARCHAR(255)           NOT NULL                  COMMENT '密码哈希（bcrypt）',
    role            VARCHAR(20)            NOT NULL                  COMMENT '角色：yama=阎王(超管) judge=判官(普通角色)',
    status          TINYINT      UNSIGNED  NOT NULL  DEFAULT 1       COMMENT '状态：1=启用 2=禁用',
    created_at      DATETIME(3)            NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',

    PRIMARY KEY (id),
    UNIQUE KEY uk_admin_username (username),

    INDEX idx_role_status (role, status)                  COMMENT '按角色和状态筛选',

    CONSTRAINT chk_admin_role CHECK (role IN ('yama', 'judge')),
    CONSTRAINT chk_admin_status CHECK (status IN (1, 2))

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='后台用户表';
```

**设计说明**：
- `role`：使用 VARCHAR 枚举值而非数字，语义清晰。MySQL 8.0 虽支持 ENUM 类型，但 VARCHAR + CHECK 约束更灵活（新增角色不需 ALTER TABLE）
- `yama`（阎王）：超级管理员，拥有全部权限
- `judge`（判官）：普通角色，权限受限（具体权限边界待设计团队确认）

### 2.5 lifespan_log — 寿命变更日志表

```sql
CREATE TABLE lifespan_log (
    id              BIGINT       UNSIGNED  NOT NULL  AUTO_INCREMENT  COMMENT '主键ID',
    user_id         BIGINT       UNSIGNED  NOT NULL                  COMMENT '用户ID（关联user_life.id）',
    change_type     VARCHAR(30)            NOT NULL                  COMMENT '变更类型：daily_decay=每日衰减 manual_adjust=管理员手动调整',
    change_amount   INT                    NOT NULL                  COMMENT '变更数量（正数=增加，负数=减少）',
    lifespan_before INT                    NOT NULL                  COMMENT '变更前寿命',
    lifespan_after  INT                    NOT NULL                  COMMENT '变更后寿命',
    operator_id     BIGINT       UNSIGNED  NULL     DEFAULT NULL     COMMENT '操作者ID（关联admin_user.id，系统自动时为NULL）',
    reason          VARCHAR(255)           NOT NULL  DEFAULT ''      COMMENT '变更原因',
    created_at      DATETIME(3)            NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) COMMENT '变更时间',

    PRIMARY KEY (id),

    -- 幂等性保证：同一用户同一天同类型变更只允许一条
    UNIQUE KEY uk_user_type_date (user_id, change_type, (DATE(created_at))) COMMENT '幂等性：防止每日衰减重复执行',

    INDEX idx_user_id_created (user_id, created_at DESC)  COMMENT '查询某用户的寿命变更历史',
    INDEX idx_change_type_date (change_type, (DATE(created_at))) COMMENT '按类型和日期筛选',
    INDEX idx_operator_id (operator_id)                    COMMENT '查询某管理员的操作记录',
    INDEX idx_created_at (created_at)                      COMMENT '按时间范围筛选',

    CONSTRAINT chk_change_type CHECK (change_type IN ('daily_decay', 'manual_adjust')),
    CONSTRAINT chk_lifespan_before_nonneg CHECK (lifespan_before >= 0),
    CONSTRAINT chk_lifespan_after_nonneg CHECK (lifespan_after >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='寿命变更日志表';
```

**设计说明**：

| 设计点 | 决策 | 理由 |
|--------|------|------|
| change_amount | INT（含负数） | 衰减为负数（-1），手动调整可正可负 |
| lifespan_before / lifespan_after | INT | 记录变更前后的值，便于审计和排查问题。这是用户（Java工程师）注重的可追溯性 |
| operator_id | NULL DEFAULT NULL | 系统自动衰减时为 NULL，管理员手动调整时记录操作者 |
| uk_user_type_date | 唯一索引（含函数索引） | **核心幂等设计**：`(user_id, change_type, DATE(created_at))` 联合唯一，防止同一天同一用户同一类型变更被重复记录 |
| 函数索引 `(DATE(created_at))` | MySQL 8.0+ 特性 | 对 `created_at` 取日期部分建索引，支持按天查询和幂等校验 |

> **幂等性说明**：`uk_user_type_date` 唯一索引是寿命衰减任务幂等性的第三层防护（见 [ADR-002](./adr/ADR-002-scheduler.md)）。即使 Redis 锁失效、Celery 任务重复执行，数据库的唯一约束也会阻止重复插入。

### 2.6 merit_log — 功德变更日志表

```sql
CREATE TABLE merit_log (
    id              BIGINT       UNSIGNED  NOT NULL  AUTO_INCREMENT  COMMENT '主键ID',
    target_type     VARCHAR(10)            NOT NULL                  COMMENT '目标类型：user=人生系统用户 ghost=小鬼',
    target_id       BIGINT       UNSIGNED  NOT NULL                  COMMENT '目标ID（user_life.id 或 ghost.id）',
    change_type     VARCHAR(30)            NOT NULL                  COMMENT '变更类型：task_complete=任务完成 manual_adjust=管理员手动调整',
    change_amount   INT                    NOT NULL                  COMMENT '变更数量（正数=增加，负数=减少）',
    merit_before    INT                    NOT NULL                  COMMENT '变更前功德',
    merit_after     INT                    NOT NULL                  COMMENT '变更后功德',
    task_id         BIGINT       UNSIGNED  NULL     DEFAULT NULL     COMMENT '关联的勾魂任务ID（任务完成时填写）',
    operator_id     BIGINT       UNSIGNED  NULL     DEFAULT NULL     COMMENT '操作者ID（关联admin_user.id，系统自动时为NULL）',
    reason          VARCHAR(255)           NOT NULL  DEFAULT ''      COMMENT '变更原因',
    created_at      DATETIME(3)            NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) COMMENT '变更时间',

    PRIMARY KEY (id),

    INDEX idx_target (target_type, target_id, created_at DESC) COMMENT '查询某目标的功德变更历史',
    INDEX idx_change_type (change_type)                    COMMENT '按变更类型筛选',
    INDEX idx_task_id (task_id)                            COMMENT '通过任务ID查询功德记录',
    INDEX idx_operator_id (operator_id)                    COMMENT '查询某管理员的操作记录',
    INDEX idx_created_at (created_at)                      COMMENT '按时间范围筛选',

    CONSTRAINT chk_target_type CHECK (target_type IN ('user', 'ghost')),
    CONSTRAINT chk_merit_change_type CHECK (change_type IN ('task_complete', 'manual_adjust')),
    CONSTRAINT chk_merit_before_nonneg CHECK (merit_before >= 0),
    CONSTRAINT chk_merit_after_nonneg CHECK (merit_after >= 0)

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='功德变更日志表';
```

**设计说明**：

| 设计点 | 决策 | 理由 |
|--------|------|------|
| target_type + target_id | 多态关联 | 功德变更可针对用户或小鬼，使用 target_type 区分。比建两张表更简洁 |
| task_id | NULL DEFAULT NULL | 任务完成产生的功德变更关联任务ID，便于追溯。手动调整时为 NULL |
| merit_before / merit_after | INT | 记录变更前后的值，审计可追溯 |
| idx_target | 联合索引 | 核心查询：`WHERE target_type=? AND target_id=? ORDER BY created_at DESC` |
| 无唯一约束 | — | 功德变更不像寿命衰减有"每天一次"的幂等需求。任务完成时的幂等性由 soul_harvest_task 的状态校验保证（只有 claimed 状态才能转为 completed） |

### 2.7 identity_config — 身份配置表

```sql
CREATE TABLE identity_config (
    identity_type       TINYINT  UNSIGNED  NOT NULL  COMMENT '身份类型：1=人类 2=动物 3=植物 4=微生物',
    lifespan_min        INT                NOT NULL  COMMENT '寿命下限（含）',
    lifespan_max        INT                NOT NULL  COMMENT '寿命上限（含）',
    probability_weight  INT                NOT NULL  DEFAULT 1 COMMENT '概率权重（相对值，用于加权随机）',
    description         VARCHAR(100)       NOT NULL  DEFAULT '' COMMENT '身份描述',
    created_at          DATETIME(3)        NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) COMMENT '创建时间',
    updated_at          DATETIME(3)        NOT NULL  DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3) COMMENT '更新时间',

    PRIMARY KEY (identity_type),

    CONSTRAINT chk_config_lifespan_range CHECK (lifespan_min > 0 AND lifespan_max >= lifespan_min),
    CONSTRAINT chk_probability_weight CHECK (probability_weight > 0),
    CONSTRAINT chk_config_identity_type CHECK (identity_type IN (1, 2, 3, 4))

) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='身份配置表';
```

**设计说明**：
- 主键为 `identity_type`（非自增），因为身份类型是固定枚举值
- `probability_weight` 是相对权重（非百分比），4 种类型的权重之和不需要等于 100。例如 `[35, 15, 10, 40]` 总和为 100，但 `[7, 3, 2, 8]` 效果相同
- `lifespan_min > 0`：寿命最小值为 1，不允许 0（0 意味着注册即死亡）
- 此表数据量极小（4 行），查询走主键索引，性能无忧

---

## 3. 索引设计说明

### 3.1 索引清单总览

| 表名 | 索引名 | 类型 | 字段 | 服务查询 |
|------|--------|------|------|---------|
| user_life | uk_username | UNIQUE | username | 注册时用户名唯一性校验、登录查询 |
| user_life | idx_status_lifespan | INDEX | (status, lifespan) | 寿命衰减任务：`WHERE status=1 AND lifespan>0` |
| user_life | idx_identity_type | INDEX | identity_type | 后管：按身份类型筛选用户 |
| user_life | idx_status | INDEX | status | 后管：按状态筛选用户 |
| user_life | idx_created_at | INDEX | created_at | 后管：按注册时间排序 |
| ghost | uk_ghost_name | UNIQUE | ghost_name | 小鬼名唯一性校验、登录查询 |
| ghost | idx_status | INDEX | status | 后管：按状态筛选小鬼 |
| ghost | idx_total_merit | INDEX | total_merit DESC | 功德排行榜 |
| soul_harvest_task | idx_status_created | INDEX | (status, created_at) | 小鬼：待领取任务列表 |
| soul_harvest_task | idx_user_id | INDEX | user_id | 后管/人生系统：查询某用户的任务 |
| soul_harvest_task | idx_ghost_id_status | INDEX | (ghost_id, status) | 小鬼：我的任务列表 |
| soul_harvest_task | idx_status | INDEX | status | 后管：任务统计 |
| admin_user | uk_admin_username | UNIQUE | username | 管理员登录 |
| admin_user | idx_role_status | INDEX | (role, status) | 后管：按角色筛选管理员 |
| lifespan_log | uk_user_type_date | UNIQUE | (user_id, change_type, DATE(created_at)) | 幂等性保证 |
| lifespan_log | idx_user_id_created | INDEX | (user_id, created_at DESC) | 用户寿命变更历史 |
| lifespan_log | idx_change_type_date | INDEX | (change_type, DATE(created_at)) | 按类型和日期筛选 |
| lifespan_log | idx_operator_id | INDEX | operator_id | 管理员操作记录 |
| lifespan_log | idx_created_at | INDEX | created_at | 按时间范围筛选 |
| merit_log | idx_target | INDEX | (target_type, target_id, created_at DESC) | 目标功德变更历史 |
| merit_log | idx_change_type | INDEX | change_type | 按变更类型筛选 |
| merit_log | idx_task_id | INDEX | task_id | 通过任务追溯功德记录 |
| merit_log | idx_operator_id | INDEX | operator_id | 管理员操作记录 |
| merit_log | idx_created_at | INDEX | created_at | 按时间范围筛选 |

### 3.2 关键查询的 EXPLAIN 分析

**查询1：寿命衰减任务 — 批量查询活跃用户**

```sql
-- 查询所有需要扣减寿命的用户
SELECT id, lifespan FROM user_life WHERE status = 1 AND lifespan > 0;

-- 预期执行计划：使用 idx_status_lifespan，type=range
-- EXPLAIN:
--   type: range
--   key: idx_status_lifespan
--   rows: 估算行数
--   Extra: Using index condition
```

**查询2：小鬼查看待领取任务**

```sql
SELECT * FROM soul_harvest_task
WHERE status = 'pending'
ORDER BY created_at ASC
LIMIT 20 OFFSET 0;

-- 预期执行计划：使用 idx_status_created
-- EXPLAIN:
--   type: ref
--   key: idx_status_created
--   Extra: Using where
```

**查询3：小鬼领取任务（行锁）**

```sql
-- 事务内加行锁
SELECT * FROM soul_harvest_task
WHERE id = ? AND status = 'pending'
FOR UPDATE;

-- 预期执行计划：PRIMARY KEY 查找，type=const
-- FOR UPDATE 对命中的行加 X 锁
```

**查询4：后管用户列表（多条件筛选 + 分页）**

```sql
SELECT * FROM user_life
WHERE 1=1
  AND status = 1              -- 可选条件
  AND identity_type = 1       -- 可选条件
ORDER BY created_at DESC
LIMIT 20 OFFSET 0;

-- 多条件组合查询，MySQL 优化器会选择最优索引
-- 单条件时走 idx_status 或 idx_identity_type
-- 无条件时走 idx_created_at（避免全表扫描）
```

**查询5：寿命变更日志幂等校验**

```sql
-- 寿命衰减任务执行前检查是否已执行
SELECT COUNT(*) FROM lifespan_log
WHERE user_id = ? AND change_type = 'daily_decay' AND DATE(created_at) = CURDATE();

-- 使用 uk_user_type_date 唯一索引
-- 或者更高效：直接尝试 INSERT，依赖唯一约束拦截重复
```

### 3.3 索引设计原则

1. **覆盖高频查询**：每个索引对应一个明确的查询场景，避免无用索引
2. **联合索引左前缀**：联合索引的字段顺序按区分度从高到低排列（如 `idx_status_lifespan` 中 status 区分度高于 lifespan）
3. **避免过度索引**：每张表索引数控制在 5 个以内，减少写入开销
4. **函数索引**：MySQL 8.0+ 支持函数索引（如 `DATE(created_at)`），用于幂等性约束
5. **降序索引**：MySQL 8.0+ 支持降序索引（如 `idx_total_merit DESC`），优化 ORDER BY DESC 查询

---

## 4. 事务边界说明

### 4.1 事务边界清单

| 事务场景 | 涉及表 | 操作 | 隔离级别 | 锁策略 |
|---------|--------|------|---------|--------|
| 寿命每日衰减 | user_life, lifespan_log, soul_harvest_task | 批量扣减寿命 + 写日志 + 生成任务 | READ COMMITTED | 乐观更新 + 唯一约束兜底 |
| 用户注册 | user_life | 插入用户 | READ COMMITTED | 唯一约束保证用户名唯一 |
| 小鬼领取任务 | soul_harvest_task | 行锁 + 更新状态 | READ COMMITTED | `SELECT ... FOR UPDATE` 行锁 |
| 小鬼完成任务 | soul_harvest_task, ghost, merit_log | 任务状态更新 + 功德增加 + 写日志 | READ COMMITTED | `SELECT ... FOR UPDATE` 行锁 |
| 管理员调整寿命 | user_life, lifespan_log | 更新寿命 + 写日志 | READ COMMITTED | `SELECT ... FOR UPDATE` 行锁 |
| 管理员调整功德 | user_life/ghost, merit_log | 更新功德 + 写日志 | READ COMMITTED | `SELECT ... FOR UPDATE` 行锁 |

### 4.2 事务隔离级别选择

**统一使用 READ COMMITTED（RC）**，理由：

1. **避免幻读问题**：本项目的并发场景（任务领取）通过行锁 + 状态校验处理，不依赖间隙锁
2. **减少锁竞争**：RC 不加间隙锁，并发性能优于 REPEATABLE READ（RR）
3. **符合常见实践**：很多互联网项目（如阿里、美团）使用 RC 隔离级别
4. **MySQL 默认是 RR**：需在连接配置中显式设置 `transaction_isolation = READ-COMMITTED`

### 4.3 关键事务伪代码

**事务1：小鬼领取勾魂任务**

```python
async def claim_task(db: AsyncSession, task_id: int, ghost_id: int):
    """
    小鬼领取勾魂任务。
    事务边界：SELECT FOR UPDATE → UPDATE → COMMIT
    并发安全：行锁防止多个小鬼同时领取同一任务
    """
    # 1. 行锁查询任务（FOR UPDATE）
    result = await db.execute(
        select(SoulHarvestTask)
        .where(
            SoulHarvestTask.id == task_id,
            SoulHarvestTask.status == "pending"
        )
        .with_for_update()  # SELECT ... FOR UPDATE
    )
    task = result.scalar_one_or_none()

    if task is None:
        raise BizError(40401, "任务不存在或已被领取")

    # 2. 更新任务状态
    task.status = "claimed"
    task.ghost_id = ghost_id
    task.claimed_at = datetime.utcnow()

    await db.commit()
    return task
```

**事务2：小鬼完成勾魂任务**

```python
async def complete_task(db: AsyncSession, task_id: int, ghost_id: int):
    """
    小鬼完成勾魂任务。
    事务边界：行锁任务 → 行锁小鬼 → 更新任务 → 更新功德 → 写日志 → COMMIT
    数据一致性：任务完成 + 功德发放 + 日志记录，同一事务原子性保证
    """
    # 1. 行锁查询任务，验证归属
    task_result = await db.execute(
        select(SoulHarvestTask)
        .where(
            SoulHarvestTask.id == task_id,
            SoulHarvestTask.ghost_id == ghost_id,
            SoulHarvestTask.status == "claimed"
        )
        .with_for_update()
    )
    task = task_result.scalar_one_or_none()

    if task is None:
        raise BizError(40401, "任务不存在或状态不符")

    # 2. 行锁查询小鬼（防止功德并发更新）
    ghost_result = await db.execute(
        select(Ghost)
        .where(Ghost.id == ghost_id)
        .with_for_update()
    )
    ghost = ghost_result.scalar_one_or_none()

    # 3. 更新任务状态
    merit_before = ghost.total_merit
    merit_after = merit_before + task.merit_reward

    task.status = "completed"
    task.completed_at = datetime.utcnow()

    # 4. 更新小鬼功德
    ghost.total_merit = merit_after

    # 5. 写入功德变更日志
    db.add(MeritLog(
        target_type="ghost",
        target_id=ghost_id,
        change_type="task_complete",
        change_amount=task.merit_reward,
        merit_before=merit_before,
        merit_after=merit_after,
        task_id=task_id,
        operator_id=None,
        reason=f"完成任务 #{task_id}"
    ))

    # 6. 更新用户状态为已死亡
    await db.execute(
        update(UserLife)
        .where(UserLife.id == task.user_id)
        .values(status=3)  # 已死亡
    )

    await db.commit()
    return task, ghost
```

**事务3：管理员调整寿命**

```python
async def adjust_lifespan(
    db: AsyncSession,
    user_id: int,
    delta: int,
    operator_id: int,
    reason: str
):
    """
    管理员手动调整用户寿命。
    事务边界：行锁用户 → 更新寿命 → 写日志 → COMMIT
    审计性：记录变更前/后值、操作者、原因
    """
    # 1. 行锁查询用户
    result = await db.execute(
        select(UserLife)
        .where(UserLife.id == user_id)
        .with_for_update()
    )
    user = result.scalar_one_or_none()

    if user is None:
        raise BizError(40401, "用户不存在")

    lifespan_before = user.lifespan
    lifespan_after = max(0, lifespan_before + delta)  # 不允许负数

    # 2. 更新寿命
    user.lifespan = lifespan_after

    # 3. 写入变更日志
    db.add(LifespanLog(
        user_id=user_id,
        change_type="manual_adjust",
        change_amount=delta,
        lifespan_before=lifespan_before,
        lifespan_after=lifespan_after,
        operator_id=operator_id,
        reason=reason
    ))

    await db.commit()
    return user
```

### 4.4 死锁预防

| 规则 | 说明 |
|------|------|
| 固定加锁顺序 | 同一事务中涉及多行加锁时，按 ID 升序加锁 |
| 缩短事务时间 | 事务内不做耗时操作（如网络调用、文件 IO） |
| 避免大事务 | 批量更新（如寿命衰减）分批处理，每批 1000 行 |
| 重试机制 | 捕获死锁异常（MySQL errno=1213），自动重试（最多 3 次） |

---

## 5. 种子数据

### 5.1 身份配置初始化

```sql
INSERT INTO identity_config (identity_type, lifespan_min, lifespan_max, probability_weight, description) VALUES
(1, 1, 100,    35, '人类 — 标准寿命，寿命范围 1-100'),
(2, 1, 10000,  15, '动物 — 长寿可能，寿命范围 1-10000'),
(3, 1, 100000, 10, '植物 — 极长寿命，寿命范围 1-100000'),
(4, 1, 10,     40, '微生物 — 极短寿命，寿命范围 1-10');
```

### 5.2 阎王（超级管理员）初始化

```sql
-- 密码: admin123 (bcrypt hash)
-- 实际使用时应通过 init_db.py 脚本生成，此处仅为示例
INSERT INTO admin_user (username, password_hash, role, status) VALUES
('yama', '$2b$12$placeholder_bcrypt_hash_replace_in_production', 'yama', 1);
```

### 5.3 测试用小鬼（开发环境）

```sql
-- 密码: ghost123 (bcrypt hash)
INSERT INTO ghost (ghost_name, password_hash, total_merit, level, status) VALUES
('小鬼甲', '$2b$12$placeholder_bcrypt_hash_replace_in_production', 0, 1, 1),
('小鬼乙', '$2b$12$placeholder_bcrypt_hash_replace_in_production', 50, 2, 1);
```

> **注意**：以上 bcrypt 哈希为占位符，实际初始化时应通过 `scripts/init_db.py` 脚本使用 `passlib` 生成真实哈希。

---

## 附录：字段类型速查

| 字段类型 | 使用场景 | 本项目使用 |
|---------|---------|-----------|
| BIGINT UNSIGNED | 自增主键、外键引用 | id, user_id, ghost_id, operator_id, task_id |
| INT | 数值字段（可能为负） | lifespan, merit, total_merit, change_amount, merit_reward |
| TINYINT UNSIGNED | 小范围枚举 | identity_type, status（user_life/ghost/admin_user） |
| VARCHAR(10-255) | 字符串字段 | username, ghost_name, password_hash, status(task), role, change_type 等 |
| DATETIME(3) | 时间戳（毫秒精度） | created_at, updated_at, claimed_at, completed_at |