# 阎王生死簿管理系统 — API 设计

> **版本**: v1.0  
> **作者**: 程基岩（engineering-lead）  
> **日期**: 2026-07-10  
> **基础路径**: `/api/v1`

---

## 目录

1. [通用约定](#1-通用约定)
2. [认证机制](#2-认证机制)
3. [人生系统 API](#3-人生系统-api)
4. [小鬼系统 API](#4-小鬼系统-api)
5. [后管系统 API](#5-后管系统-api)
6. [错误码总表](#6-错误码总表)

---

## 1. 通用约定

### 1.1 统一响应格式

**所有接口**统一返回以下 JSON 结构：

```json
{
  "code": 0,
  "message": "success",
  "data": { ... },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

| 字段 | 类型 | 说明 |
|------|------|------|
| code | int | 业务状态码，0 表示成功，非 0 表示错误 |
| message | string | 状态描述，成功为 "success"，错误时为具体错误信息 |
| data | object/array/null | 业务数据，错误时为 null |
| timestamp | string | ISO 8601 时间戳（UTC，毫秒精度） |

### 1.2 分页响应格式

列表查询统一使用分页：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [ ... ],
    "total": 150,
    "page": 1,
    "page_size": 20,
    "total_pages": 8
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

### 1.3 请求头约定

| Header | 值 | 说明 |
|--------|---|------|
| Content-Type | application/json | 所有 POST/PUT 请求体为 JSON |
| Authorization | Bearer {access_token} | 需认证的接口必须携带 |

### 1.4 路径前缀

| 系统 | 路径前缀 | 认证要求 |
|------|---------|---------|
| 人生系统 | /api/v1/life | 注册无需认证，其余需 JWT |
| 小鬼系统 | /api/v1/ghost | 登录无需认证，其余需 JWT |
| 后管系统 | /api/v1/admin | 登录无需认证，其余需 JWT + 角色权限 |

---

## 2. 认证机制

### 2.1 JWT Token 结构

```json
{
  "sub": "123",          // 用户ID
  "type": "life",        // 用户类型：life/ghost/admin
  "role": null,          // 角色（仅 admin 类型有值：yama/judge）
  "exp": 1720620757,     // 过期时间（Unix timestamp）
  "iat": 1720613557      // 签发时间
}
```

### 2.2 Token 生命周期

| Token 类型 | 有效期 | 刷新机制 |
|-----------|--------|---------|
| Access Token | 2 小时 | 过期后需重新登录或使用 Refresh Token |
| Refresh Token | 7 天 | 调用刷新接口获取新 Access Token |

### 2.3 认证流程

```
1. 客户端 → POST /api/v1/{system}/login → 服务端验证账密
2. 服务端 → 签发 Access Token + Refresh Token → 客户端存储
3. 客户端 → 携带 Authorization: Bearer {token} → 访问受保护接口
4. Token 过期 → 客户端 → POST /api/v1/{system}/refresh → 获取新 Token
5. 用户登出 → 服务端将 Token 加入 Redis 黑名单 → Token 失效
```

---

## 3. 人生系统 API

### 3.1 POST /api/v1/life/register — 用户注册

注册并随机生成身份和寿命。

**权限**: 无需认证

**请求体**:
```json
{
  "username": "zhangsan",
  "password": "my_password_123"
}
```

| 参数 | 类型 | 必填 | 校验规则 |
|------|------|------|---------|
| username | string | 是 | 长度 3-50，仅允许字母、数字、下划线 |
| password | string | 是 | 长度 6-64 |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1001,
    "username": "zhangsan",
    "identity_type": 1,
    "identity_description": "人类 — 标准寿命",
    "lifespan": 73,
    "merit": 0,
    "status": 1,
    "status_description": "活跃",
    "created_at": "2026-07-10T15:32:37.123Z"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 400 | 40001 | 用户名长度需在 3-50 之间 | 用户名格式不符 |
| 400 | 40001 | 密码长度需在 6-64 之间 | 密码格式不符 |
| 409 | 40902 | 用户名已被占用 | 用户名重复 |

---

### 3.2 POST /api/v1/life/login — 用户登录

**权限**: 无需认证

**请求体**:
```json
{
  "username": "zhangsan",
  "password": "my_password_123"
}
```

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 7200,
    "user": {
      "user_id": 1001,
      "username": "zhangsan",
      "identity_type": 1,
      "identity_description": "人类 — 标准寿命",
      "lifespan": 73,
      "merit": 0,
      "status": 1,
      "status_description": "活跃"
    }
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 401 | 40102 | 用户名或密码错误 | 账密不匹配 |
| 403 | 40302 | 账号已被封禁 | status=4 |

---

### 3.3 GET /api/v1/life/lifespan — 查看寿命

**权限**: 需认证（life 类型 JWT）

**请求参数**: 无

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1001,
    "username": "zhangsan",
    "lifespan": 72,
    "identity_type": 1,
    "identity_description": "人类 — 标准寿命",
    "status": 1,
    "status_description": "活跃"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 3.4 GET /api/v1/life/profile — 查看个人信息

**权限**: 需认证（life 类型 JWT）

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1001,
    "username": "zhangsan",
    "identity_type": 1,
    "identity_description": "人类 — 标准寿命",
    "lifespan": 72,
    "merit": 10,
    "status": 1,
    "status_description": "活跃",
    "created_at": "2026-07-01T08:00:00.000Z"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 3.5 GET /api/v1/life/merit-log — 查看功德变更记录

**权限**: 需认证（life 类型 JWT）

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数（最大 100） |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 5001,
        "change_type": "manual_adjust",
        "change_type_description": "管理员手动调整",
        "change_amount": 10,
        "merit_before": 0,
        "merit_after": 10,
        "reason": "新手奖励",
        "created_at": "2026-07-05T10:00:00.000Z"
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 3.6 POST /api/v1/life/refresh — 刷新 Token

**权限**: 需携带有效的 Refresh Token

**请求体**:
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 7200
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 3.7 POST /api/v1/life/logout — 登出

**权限**: 需认证

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": null,
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

## 4. 小鬼系统 API

### 4.1 POST /api/v1/ghost/login — 小鬼登录

**权限**: 无需认证

**请求体**:
```json
{
  "ghost_name": "小鬼甲",
  "password": "ghost123"
}
```

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 7200,
    "ghost": {
      "ghost_id": 1,
      "ghost_name": "小鬼甲",
      "total_merit": 0,
      "level": 1,
      "status": 1,
      "status_description": "活跃"
    }
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 401 | 40102 | 小鬼名或密码错误 | 账密不匹配 |
| 403 | 40302 | 账号已被封禁 | status=2 |

---

### 4.2 GET /api/v1/ghost/tasks — 查看待领取任务列表

**权限**: 需认证（ghost 类型 JWT）

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数（最大 50） |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "task_id": 2001,
        "user_id": 1001,
        "user_username": "zhangsan",
        "user_identity_type": 1,
        "user_identity_description": "人类",
        "merit_reward": 10,
        "created_at": "2026-07-10T00:00:00.000Z"
      }
    ],
    "total": 15,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 4.3 POST /api/v1/ghost/tasks/{task_id}/claim — 领取任务

**权限**: 需认证（ghost 类型 JWT）

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| task_id | int | 任务ID |

**请求体**: 无

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "task_id": 2001,
    "user_id": 1001,
    "user_username": "zhangsan",
    "status": "claimed",
    "status_description": "已领取",
    "merit_reward": 10,
    "claimed_at": "2026-07-10T15:32:37.123Z"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 404 | 40401 | 任务不存在 | task_id 无效 |
| 409 | 40901 | 任务已被其他小鬼领取 | 并发竞争失败 |

---

### 4.4 POST /api/v1/ghost/tasks/{task_id}/complete — 完成任务

**权限**: 需认证（ghost 类型 JWT），且任务必须属于当前小鬼

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| task_id | int | 任务ID |

**请求体**: 无

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "task_id": 2001,
    "status": "completed",
    "status_description": "已完成",
    "merit_earned": 10,
    "ghost_total_merit": 10,
    "completed_at": "2026-07-10T15:32:37.123Z"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 404 | 40401 | 任务不存在 | task_id 无效 |
| 403 | 40301 | 无权操作此任务 | 任务不属于当前小鬼 |
| 409 | 40903 | 任务状态不允许完成 | 任务不是 claimed 状态 |

---

### 4.5 GET /api/v1/ghost/my-tasks — 查看我的任务

**权限**: 需认证（ghost 类型 JWT）

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| status | string | 否 | — | 筛选状态：claimed/completed/failed |
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数 |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "task_id": 2001,
        "user_id": 1001,
        "user_username": "zhangsan",
        "user_identity_type": 1,
        "user_identity_description": "人类",
        "status": "claimed",
        "status_description": "已领取",
        "merit_reward": 10,
        "created_at": "2026-07-10T00:00:00.000Z",
        "claimed_at": "2026-07-10T15:30:00.000Z",
        "completed_at": null
      }
    ],
    "total": 5,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 4.6 GET /api/v1/ghost/merit — 查看功德

**权限**: 需认证（ghost 类型 JWT）

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "ghost_id": 1,
    "ghost_name": "小鬼甲",
    "total_merit": 50,
    "level": 2,
    "completed_task_count": 5,
    "ranking": 3
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 4.7 GET /api/v1/ghost/merit-log — 查看功德变更记录

**权限**: 需认证（ghost 类型 JWT）

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数 |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 3001,
        "change_type": "task_complete",
        "change_type_description": "任务完成",
        "change_amount": 10,
        "merit_before": 40,
        "merit_after": 50,
        "task_id": 2005,
        "reason": "完成任务 #2005",
        "created_at": "2026-07-09T14:00:00.000Z"
      }
    ],
    "total": 5,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 4.8 POST /api/v1/ghost/logout — 小鬼登出

**权限**: 需认证

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": null,
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

## 5. 后管系统 API

### 5.1 POST /api/v1/admin/login — 管理员登录

**权限**: 无需认证

**请求体**:
```json
{
  "username": "yama",
  "password": "admin123"
}
```

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "token_type": "bearer",
    "expires_in": 7200,
    "admin": {
      "admin_id": 1,
      "username": "yama",
      "role": "yama",
      "role_description": "阎王"
    }
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 401 | 40102 | 用户名或密码错误 | 账密不匹配 |
| 403 | 40302 | 账号已被禁用 | status=2 |

---

### 5.2 GET /api/v1/admin/users — 用户列表

**权限**: 需认证（admin 类型 JWT），判官可访问

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数（最大 100） |
| username | string | 否 | — | 用户名模糊搜索 |
| identity_type | int | 否 | — | 身份类型筛选：1/2/3/4 |
| status | int | 否 | — | 状态筛选：1/2/3/4 |
| sort_by | string | 否 | created_at | 排序字段：created_at/lifespan/merit |
| sort_order | string | 否 | desc | 排序方向：asc/desc |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "user_id": 1001,
        "username": "zhangsan",
        "identity_type": 1,
        "identity_description": "人类",
        "lifespan": 72,
        "merit": 10,
        "status": 1,
        "status_description": "活跃",
        "created_at": "2026-07-01T08:00:00.000Z"
      }
    ],
    "total": 150,
    "page": 1,
    "page_size": 20,
    "total_pages": 8
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.3 GET /api/v1/admin/users/{user_id} — 用户详情

**权限**: 需认证（admin 类型 JWT）

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| user_id | int | 用户ID |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1001,
    "username": "zhangsan",
    "identity_type": 1,
    "identity_description": "人类 — 标准寿命",
    "lifespan": 72,
    "merit": 10,
    "status": 1,
    "status_description": "活跃",
    "created_at": "2026-07-01T08:00:00.000Z",
    "updated_at": "2026-07-10T00:00:00.000Z",
    "task_count": {
      "pending": 0,
      "claimed": 0,
      "completed": 1,
      "failed": 0
    }
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 404 | 40402 | 用户不存在 | user_id 无效 |

---

### 5.4 PUT /api/v1/admin/users/{user_id}/lifespan — 调整寿命

**权限**: 需认证（admin 类型 JWT），判官可访问

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| user_id | int | 用户ID |

**请求体**:
```json
{
  "delta": -10,
  "reason": "惩罚：作恶多端"
}
```

| 参数 | 类型 | 必填 | 校验规则 | 说明 |
|------|------|------|---------|------|
| delta | int | 是 | 范围 [-1000000, 1000000] | 变更量（正数增加，负数减少） |
| reason | string | 是 | 长度 1-255 | 变更原因（审计必填） |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1001,
    "lifespan_before": 72,
    "lifespan_after": 62,
    "change_amount": -10,
    "reason": "惩罚：作恶多端"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 404 | 40402 | 用户不存在 | user_id 无效 |
| 400 | 40001 | 变更量超出允许范围 | delta 超出 [-1000000, 1000000] |
| 400 | 40002 | 变更原因不能为空 | reason 为空 |

---

### 5.5 PUT /api/v1/admin/users/{user_id}/merit — 调整功德

**权限**: 需认证（admin 类型 JWT），判官可访问

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| user_id | int | 用户ID |

**请求体**:
```json
{
  "delta": 50,
  "reason": "奖励：行善积德"
}
```

| 参数 | 类型 | 必填 | 校验规则 | 说明 |
|------|------|------|---------|------|
| delta | int | 是 | 范围 [-1000000, 1000000] | 变更量 |
| reason | string | 是 | 长度 1-255 | 变更原因 |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1001,
    "merit_before": 10,
    "merit_after": 60,
    "change_amount": 50,
    "reason": "奖励：行善积德"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.6 PUT /api/v1/admin/users/{user_id}/status — 修改用户状态

**权限**: 需认证（admin 类型 JWT），**仅阎王可操作**

**请求体**:
```json
{
  "status": 4,
  "reason": "违规封禁"
}
```

| 参数 | 类型 | 必填 | 校验规则 | 说明 |
|------|------|------|---------|------|
| status | int | 是 | 1/2/3/4 | 1=活跃 2=待勾魂 3=已死亡 4=封禁 |
| reason | string | 是 | 长度 1-255 | 操作原因 |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1001,
    "status": 4,
    "status_description": "封禁",
    "reason": "违规封禁"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

**错误响应**:

| HTTP 状态码 | code | message | 场景 |
|------------|------|---------|------|
| 403 | 40301 | 权限不足：仅阎王可执行此操作 | 判官尝试操作 |

---

### 5.7 GET /api/v1/admin/tasks — 勾魂任务列表

**权限**: 需认证（admin 类型 JWT），判官可访问

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数 |
| status | string | 否 | — | 状态筛选：pending/claimed/completed/failed |
| ghost_id | int | 否 | — | 按小鬼筛选 |
| user_id | int | 否 | — | 按用户筛选 |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "task_id": 2001,
        "user_id": 1001,
        "user_username": "zhangsan",
        "user_identity_type": 1,
        "user_identity_description": "人类",
        "status": "pending",
        "status_description": "待领取",
        "ghost_id": null,
        "ghost_name": null,
        "merit_reward": 10,
        "created_at": "2026-07-10T00:00:00.000Z",
        "claimed_at": null,
        "completed_at": null
      }
    ],
    "total": 30,
    "page": 1,
    "page_size": 20,
    "total_pages": 2
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.8 GET /api/v1/admin/ghosts — 小鬼列表

**权限**: 需认证（admin 类型 JWT），判官可访问

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数 |
| ghost_name | string | 否 | — | 小鬼名模糊搜索 |
| status | int | 否 | — | 状态筛选：1/2 |
| sort_by | string | 否 | created_at | 排序字段：created_at/total_merit/level |
| sort_order | string | 否 | desc | 排序方向 |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "ghost_id": 1,
        "ghost_name": "小鬼甲",
        "total_merit": 50,
        "level": 2,
        "status": 1,
        "status_description": "活跃",
        "created_at": "2026-07-01T08:00:00.000Z",
        "task_count": {
          "claimed": 1,
          "completed": 5,
          "failed": 0
        }
      }
    ],
    "total": 8,
    "page": 1,
    "page_size": 20,
    "total_pages": 1
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.9 GET /api/v1/admin/ghosts/{ghost_id} — 小鬼详情

**权限**: 需认证（admin 类型 JWT）

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| ghost_id | int | 小鬼ID |

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| task_page | int | 否 | 1 | 任务记录页码 |
| task_page_size | int | 否 | 10 | 任务记录每页条数 |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "ghost_id": 1,
    "ghost_name": "小鬼甲",
    "total_merit": 50,
    "level": 2,
    "status": 1,
    "status_description": "活跃",
    "created_at": "2026-07-01T08:00:00.000Z",
    "task_stats": {
      "total_claimed": 6,
      "total_completed": 5,
      "total_failed": 0,
      "current_claimed": 1,
      "total_merit_earned": 50
    },
    "recent_tasks": {
      "items": [
        {
          "task_id": 2005,
          "user_id": 1003,
          "user_username": "lisi",
          "status": "completed",
          "status_description": "已完成",
          "merit_reward": 10,
          "created_at": "2026-07-08T00:00:00.000Z",
          "claimed_at": "2026-07-08T10:00:00.000Z",
          "completed_at": "2026-07-09T14:00:00.000Z"
        }
      ],
      "total": 6,
      "page": 1,
      "page_size": 10,
      "total_pages": 1
    }
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.10 GET /api/v1/admin/logs/lifespan — 寿命变更日志

**权限**: 需认证（admin 类型 JWT），判官可访问

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数 |
| user_id | int | 否 | — | 按用户筛选 |
| change_type | string | 否 | — | 变更类型：daily_decay/manual_adjust |
| operator_id | int | 否 | — | 按操作者筛选 |
| start_date | string | 否 | — | 开始日期（YYYY-MM-DD） |
| end_date | string | 否 | — | 结束日期（YYYY-MM-DD） |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 10001,
        "user_id": 1001,
        "user_username": "zhangsan",
        "change_type": "daily_decay",
        "change_type_description": "每日衰减",
        "change_amount": -1,
        "lifespan_before": 73,
        "lifespan_after": 72,
        "operator_id": null,
        "operator_name": "系统",
        "reason": "daily_decay_2026-07-09",
        "created_at": "2026-07-09T00:00:00.123Z"
      },
      {
        "id": 10002,
        "user_id": 1001,
        "user_username": "zhangsan",
        "change_type": "manual_adjust",
        "change_type_description": "管理员手动调整",
        "change_amount": -10,
        "lifespan_before": 72,
        "lifespan_after": 62,
        "operator_id": 1,
        "operator_name": "yama",
        "reason": "惩罚：作恶多端",
        "created_at": "2026-07-10T15:32:37.123Z"
      }
    ],
    "total": 500,
    "page": 1,
    "page_size": 20,
    "total_pages": 25
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.11 GET /api/v1/admin/logs/merit — 功德变更日志

**权限**: 需认证（admin 类型 JWT），判官可访问

**查询参数**:

| 参数 | 类型 | 必填 | 默认值 | 说明 |
|------|------|------|--------|------|
| page | int | 否 | 1 | 页码 |
| page_size | int | 否 | 20 | 每页条数 |
| target_type | string | 否 | — | 目标类型：user/ghost |
| target_id | int | 否 | — | 目标ID |
| change_type | string | 否 | — | 变更类型：task_complete/manual_adjust |
| operator_id | int | 否 | — | 按操作者筛选 |
| start_date | string | 否 | — | 开始日期（YYYY-MM-DD） |
| end_date | string | 否 | — | 结束日期（YYYY-MM-DD） |

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 3001,
        "target_type": "ghost",
        "target_id": 1,
        "target_name": "小鬼甲",
        "change_type": "task_complete",
        "change_type_description": "任务完成",
        "change_amount": 10,
        "merit_before": 40,
        "merit_after": 50,
        "task_id": 2005,
        "operator_id": null,
        "operator_name": "系统",
        "reason": "完成任务 #2005",
        "created_at": "2026-07-09T14:00:00.000Z"
      }
    ],
    "total": 200,
    "page": 1,
    "page_size": 20,
    "total_pages": 10
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.12 GET /api/v1/admin/dashboard — 数据看板

**权限**: 需认证（admin 类型 JWT），判官可访问

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_stats": {
      "total_users": 1500,
      "active_users": 1200,
      "awaiting_harvest": 50,
      "dead_users": 250,
      "banned_users": 0
    },
    "task_stats": {
      "pending_tasks": 50,
      "claimed_tasks": 5,
      "completed_tasks_today": 20,
      "total_completed": 500
    },
    "ghost_stats": {
      "total_ghosts": 8,
      "active_ghosts": 6,
      "top_ghost": {
        "ghost_id": 2,
        "ghost_name": "小鬼乙",
        "total_merit": 200
      }
    },
    "identity_distribution": {
      "human": 525,
      "animal": 225,
      "plant": 150,
      "microbe": 600
    }
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.13 GET /api/v1/admin/identity-config — 身份配置列表

**权限**: 需认证（admin 类型 JWT），**仅阎王可操作**

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "identity_type": 1,
        "lifespan_min": 1,
        "lifespan_max": 100,
        "probability_weight": 35,
        "description": "人类 — 标准寿命",
        "probability_percent": "35.0%"
      },
      {
        "identity_type": 2,
        "lifespan_min": 1,
        "lifespan_max": 10000,
        "probability_weight": 15,
        "description": "动物 — 长寿可能",
        "probability_percent": "15.0%"
      },
      {
        "identity_type": 3,
        "lifespan_min": 1,
        "lifespan_max": 100000,
        "probability_weight": 10,
        "description": "植物 — 极长寿命",
        "probability_percent": "10.0%"
      },
      {
        "identity_type": 4,
        "lifespan_min": 1,
        "lifespan_max": 10,
        "probability_weight": 40,
        "description": "微生物 — 极短寿命",
        "probability_percent": "40.0%"
      }
    ]
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

### 5.14 PUT /api/v1/admin/identity-config/{identity_type} — 修改身份配置

**权限**: 需认证（admin 类型 JWT），**仅阎王可操作**

**路径参数**:

| 参数 | 类型 | 说明 |
|------|------|------|
| identity_type | int | 身份类型：1/2/3/4 |

**请求体**:
```json
{
  "lifespan_min": 1,
  "lifespan_max": 120,
  "probability_weight": 30,
  "description": "人类 — 标准寿命（调整后）"
}
```

**成功响应** (200):
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "identity_type": 1,
    "lifespan_min": 1,
    "lifespan_max": 120,
    "probability_weight": 30,
    "description": "人类 — 标准寿命（调整后）",
    "updated_at": "2026-07-10T15:32:37.123Z"
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

## 6. 错误码总表

### 6.1 通用错误码

| code | HTTP 状态码 | message | 说明 |
|------|------------|---------|------|
| 0 | 200 | success | 请求成功 |
| 40001 | 400 | 参数校验失败：{具体原因} | 请求参数不符合校验规则 |
| 40002 | 400 | 请求体格式错误 | JSON 解析失败或缺少必填字段 |
| 40101 | 401 | 未登录或 Token 已过期 | 缺少 Authorization 头或 Token 无效 |
| 40102 | 401 | 用户名或密码错误 | 登录凭证不匹配 |
| 40103 | 401 | Refresh Token 无效或已过期 | 刷新 Token 失败 |
| 40301 | 403 | 权限不足：{具体原因} | 角色权限不满足要求 |
| 40302 | 403 | 账号已被封禁/禁用 | 账号状态异常 |
| 40401 | 404 | 任务不存在或状态不符 | 资源不存在或状态不匹配 |
| 40402 | 404 | 用户不存在 | user_id 无效 |
| 40403 | 404 | 小鬼不存在 | ghost_id 无效 |
| 40901 | 409 | 任务已被其他小鬼领取 | 并发竞争失败 |
| 40902 | 409 | 用户名已被占用 | 注册时用户名重复 |
| 40903 | 409 | 任务状态不允许此操作 | 任务状态机校验失败 |
| 50001 | 500 | 服务器内部错误 | 未预期的服务端异常 |
| 50002 | 500 | 数据库操作失败 | 数据库异常 |
| 50003 | 503 | 服务暂时不可用 | Redis/数据库连接失败 |

### 6.2 错误码命名规则

```
4XXYY
│  │
│  └── 业务编号（01-99）
│
└── HTTP 状态码前缀
    400 = 客户端请求错误
    401 = 认证错误
    403 = 授权错误
    404 = 资源不存在
    409 = 业务冲突
    500 = 服务器错误
    503 = 服务不可用
```

### 6.3 错误响应示例

```json
{
  "code": 40901,
  "message": "任务已被其他小鬼领取",
  "data": null,
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

```json
{
  "code": 40001,
  "message": "参数校验失败：delta 不能为空",
  "data": {
    "errors": [
      {
        "field": "delta",
        "message": "字段不能为空"
      }
    ]
  },
  "timestamp": "2026-07-10T15:32:37.123Z"
}
```

---

## 附录：接口清单速查

### 人生系统（7 个接口）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| POST | /api/v1/life/register | 注册 | 无 |
| POST | /api/v1/life/login | 登录 | 无 |
| GET | /api/v1/life/lifespan | 查看寿命 | life JWT |
| GET | /api/v1/life/profile | 查看个人信息 | life JWT |
| GET | /api/v1/life/merit-log | 功德变更记录 | life JWT |
| POST | /api/v1/life/refresh | 刷新 Token | Refresh Token |
| POST | /api/v1/life/logout | 登出 | life JWT |

### 小鬼系统（8 个接口）

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|------|
| POST | /api/v1/ghost/login | 登录 | 无 |
| GET | /api/v1/ghost/tasks | 待领取任务列表 | ghost JWT |
| POST | /api/v1/ghost/tasks/{id}/claim | 领取任务 | ghost JWT |
| POST | /api/v1/ghost/tasks/{id}/complete | 完成任务 | ghost JWT |
| GET | /api/v1/ghost/my-tasks | 我的任务 | ghost JWT |
| GET | /api/v1/ghost/merit | 查看功德 | ghost JWT |
| GET | /api/v1/ghost/merit-log | 功德变更记录 | ghost JWT |
| POST | /api/v1/ghost/logout | 登出 | ghost JWT |

### 后管系统（14 个接口）

| 方法 | 路径 | 说明 | 认证 | 权限 |
|------|------|------|------|------|
| POST | /api/v1/admin/login | 登录 | 无 | — |
| GET | /api/v1/admin/users | 用户列表 | admin JWT | 阎王/判官 |
| GET | /api/v1/admin/users/{id} | 用户详情 | admin JWT | 阎王/判官 |
| PUT | /api/v1/admin/users/{id}/lifespan | 调整寿命 | admin JWT | 阎王/判官 |
| PUT | /api/v1/admin/users/{id}/merit | 调整功德 | admin JWT | 阎王/判官 |
| PUT | /api/v1/admin/users/{id}/status | 修改状态 | admin JWT | **仅阎王** |
| GET | /api/v1/admin/tasks | 任务列表 | admin JWT | 阎王/判官 |
| GET | /api/v1/admin/ghosts | 小鬼列表 | admin JWT | 阎王/判官 |
| GET | /api/v1/admin/ghosts/{id} | 小鬼详情 | admin JWT | 阎王/判官 |
| GET | /api/v1/admin/logs/lifespan | 寿命变更日志 | admin JWT | 阎王/判官 |
| GET | /api/v1/admin/logs/merit | 功德变更日志 | admin JWT | 阎王/判官 |
| GET | /api/v1/admin/dashboard | 数据看板 | admin JWT | 阎王/判官 |
| GET | /api/v1/admin/identity-config | 身份配置列表 | admin JWT | **仅阎王** |
| PUT | /api/v1/admin/identity-config/{type} | 修改身份配置 | admin JWT | **仅阎王** |