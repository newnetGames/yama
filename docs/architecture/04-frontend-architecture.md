# 阎王生死簿管理系统 — 前端架构

> **版本**: v1.0  
> **作者**: 程基岩（engineering-lead）  
> **日期**: 2026-07-10

---

## 目录

1. [Monorepo 策略](#1-monorepo-策略)
2. [技术选型](#2-技术选型)
3. [项目结构](#3-项目结构)
4. [路由设计](#4-路由设计)
5. [状态管理方案](#5-状态管理方案)
6. [认证方案](#6-认证方案-jwt)
7. [API 客户端封装](#7-api-客户端封装)
8. [组件库与 UI 规范](#8-组件库与-ui-规范)
9. [构建与部署](#9-构建与部署)

---

## 1. Monorepo 策略

### 1.1 决策：pnpm Monorepo + Turborepo

三个子系统（人生系统、小鬼系统、后管系统）共享大量类型定义、API 客户端、工具函数和 UI 组件。采用 Monorepo 策略，将公共代码抽取为 `shared` 包，三端各自引用。

### 1.2 Monorepo vs 多仓库对比

| 维度 | Monorepo (pnpm workspace) | 多仓库 (3 个独立项目) |
|------|--------------------------|---------------------|
| 代码复用 | shared 包直接引用，改一处生效 | 需发布 npm 包或复制代码 |
| 类型同步 | TypeScript 类型定义自动共享 | 需手动同步或发布 @types 包 |
| 开发体验 | 一个 IDE 工作区，跨包跳转/重构 | 多个 IDE 窗口，上下文切换 |
| 构建效率 | Turborepo 增量构建，只构建变更的包 | 每个仓库独立构建 |
| CI/CD | 统一管线，一键构建部署三端 | 3 条独立管线 |
| 独立性 | 各 app 仍可独立构建、独立部署 | 天然独立 |

**结论**：Monorepo 的代码复用和开发体验优势在本项目中更为重要。三端共享的类型定义和 API 客户端如果用多仓库管理，维护成本会显著增加。

### 1.3 工作区配置

```yaml
# pnpm-workspace.yaml
packages:
  - "packages/*"
```

```json
// package.json (根)
{
  "name": "yama-frontend",
  "private": true,
  "scripts": {
    "dev": "turbo run dev",
    "build": "turbo run build",
    "lint": "turbo run lint",
    "typecheck": "turbo run typecheck"
  },
  "devDependencies": {
    "turbo": "^2.0.0",
    "typescript": "^5.4.0"
  }
}
```

```json
// turbo.json
{
  "$schema": "https://turbo.build/schema.json",
  "tasks": {
    "build": {
      "dependsOn": ["^build"],
      "outputs": ["dist/**"]
    },
    "dev": {
      "cache": false,
      "persistent": true
    },
    "lint": {},
    "typecheck": {}
  }
}
```

---

## 2. 技术选型

### 2.1 选型清单

| 领域 | 选型 | 版本 | 选型理由 |
|------|------|------|---------|
| UI 框架 | React | 18.3+ | 生态成熟，Hooks API 完善，团队熟悉度高 |
| 类型系统 | TypeScript | 5.4+ | 静态类型检查，与后端 Pydantic Schema 对齐 |
| 构建工具 | Vite | 5.3+ | 极速 HMR，ESM 原生支持，配置简单 |
| 路由 | React Router | 6.24+ | React 生态标准路由方案，支持嵌套路由/懒加载 |
| 客户端状态 | Zustand | 4.5+ | 轻量、无 Provider 嵌套、TypeScript 友好 |
| 服务端状态 | TanStack Query | 5.40+ | 缓存/重试/乐观更新，减少手写 loading/error |
| 组件库 | Ant Design | 5.19+ | 企业级 UI，ProTable/ProForm 适配后管场景 |
| HTTP 客户端 | Axios | 1.7+ | 拦截器机制统一处理 Token/错误 |
| 日期处理 | dayjs | 1.11+ | 轻量，API 与 moment.js 兼容 |
| 包管理器 | pnpm | 9.0+ | Monorepo 友好，磁盘占用小 |
| 构建编排 | Turborepo | 2.0+ | 增量构建、并行任务、远程缓存 |

### 2.2 状态管理分工

| 状态类型 | 管理工具 | 示例 |
|---------|---------|------|
| 客户端状态（UI 状态、认证信息） | Zustand | 当前登录用户、侧边栏折叠状态、Token |
| 服务端状态（API 数据） | TanStack Query | 用户列表、任务列表、日志数据 |

**为什么不只用 Zustand**：服务端状态（列表数据、分页、缓存、自动刷新）用 TanStack Query 管理更高效，它内建了缓存失效、后台刷新、乐观更新、请求去重等能力，手写这些逻辑容易出错且代码量大。

**为什么不只用 TanStack Query**：认证状态（Token、当前用户信息）是纯客户端状态，不来自 API 查询（登录后存入），用 Zustand 管理更自然，且可以在非 React 环境中使用（如 Axios 拦截器中读取 Token）。

---

## 3. 项目结构

### 3.1 完整目录树

```
yama-frontend/
├── packages/
│   │
│   ├── shared/                         # 三端共享包
│   │   ├── src/
│   │   │   ├── types/                  # TypeScript 类型定义
│   │   │   │   ├── common.ts           # ApiResponse, Pagination, ErrorCode
│   │   │   │   ├── life.ts             # 人生系统类型
│   │   │   │   ├── ghost.ts            # 小鬼系统类型
│   │   │   │   └── admin.ts            # 后管系统类型
│   │   │   ├── api/                    # API 客户端
│   │   │   │   ├── client.ts           # Axios 实例 + 拦截器
│   │   │   │   ├── life.ts             # 人生系统 API
│   │   │   │   ├── ghost.ts            # 小鬼系统 API
│   │   │   │   └── admin.ts            # 后管系统 API
│   │   │   ├── hooks/                  # 共享 Hooks
│   │   │   │   ├── useAuth.ts          # 认证 Hook
│   │   │   │   └── usePagination.ts    # 分页 Hook
│   │   │   ├── utils/                  # 工具函数
│   │   │   │   ├── format.ts           # 格式化（日期/数字/状态）
│   │   │   │   ├── constants.ts        # 常量定义（身份类型/状态映射）
│   │   │   │   └── storage.ts          # localStorage 封装
│   │   │   └── index.ts                # 统一导出
│   │   ├── package.json
│   │   └── tsconfig.json
│   │
│   ├── life-app/                       # 人生系统
│   │   ├── src/
│   │   │   ├── main.tsx                # 入口
│   │   │   ├── App.tsx                 # 路由定义
│   │   │   ├── pages/
│   │   │   │   ├── Register.tsx        # 注册页
│   │   │   │   ├── Login.tsx           # 登录页
│   │   │   │   ├── Lifespan.tsx        # 寿命查看
│   │   │   │   ├── Profile.tsx         # 个人信息
│   │   │   │   └── MeritLog.tsx        # 功德记录
│   │   │   ├── components/
│   │   │   │   ├── IdentityCard.tsx    # 身份卡片
│   │   │   │   ├── LifespanBar.tsx     # 寿命进度条
│   │   │   │   └── Layout.tsx          # 页面布局
│   │   │   ├── store/
│   │   │   │   └── authStore.ts        # 认证状态
│   │   │   └── vite-env.d.ts
│   │   ├── index.html
│   │   ├── vite.config.ts
│   │   ├── package.json
│   │   └── tsconfig.json
│   │
│   ├── ghost-app/                      # 小鬼系统
│   │   ├── src/
│   │   │   ├── main.tsx
│   │   │   ├── App.tsx
│   │   │   ├── pages/
│   │   │   │   ├── Login.tsx
│   │   │   │   ├── TaskList.tsx        # 待领取任务
│   │   │   │   ├── MyTasks.tsx         # 我的任务
│   │   │   │   ├── Merit.tsx           # 功德面板
│   │   │   │   └── MeritLog.tsx        # 功德记录
│   │   │   ├── components/
│   │   │   │   ├── TaskCard.tsx        # 任务卡片
│   │   │   │   ├── MeritBadge.tsx      # 功德徽章
│   │   │   │   └── Layout.tsx
│   │   │   └── store/
│   │   │       └── authStore.ts
│   │   └── ...
│   │
│   └── admin-app/                      # 后管系统
│       ├── src/
│       │   ├── main.tsx
│       │   ├── App.tsx
│       │   ├── layouts/
│       │   │   └── AdminLayout.tsx     # 侧边栏 + 面包屑布局
│       │   ├── pages/
│       │   │   ├── Login.tsx
│       │   │   ├── Dashboard.tsx       # 数据看板
│       │   │   ├── UserList.tsx        # 用户管理
│       │   │   ├── UserDetail.tsx      # 用户详情
│       │   │   ├── TaskList.tsx        # 任务管理
│       │   │   ├── GhostList.tsx       # 小鬼管理
│       │   │   ├── GhostDetail.tsx     # 小鬼详情
│       │   │   ├── LifespanLog.tsx     # 寿命日志
│       │   │   ├── MeritLog.tsx        # 功德日志
│       │   │   └── IdentityConfig.tsx  # 身份配置（仅阎王）
│       │   ├── components/
│       │   │   ├── UserTable.tsx
│       │   │   ├── TaskTable.tsx
│       │   │   ├── GhostTable.tsx
│       │   │   ├── LogTable.tsx
│       │   │   └── StatsCard.tsx
│       │   └── store/
│       │       └── authStore.ts
│       └── ...
│
├── pnpm-workspace.yaml
├── turbo.json
├── package.json
├── .npmrc
└── tsconfig.base.json                  # 共享 TS 配置
```

### 3.2 共享包设计

`shared` 包是三端复用的核心，包含：

| 模块 | 内容 | 被谁使用 |
|------|------|---------|
| `types/` | TypeScript 类型定义（与后端 Schema 对齐） | 三端全部 |
| `api/client.ts` | Axios 实例 + 请求/响应拦截器 | 三端全部 |
| `api/life.ts` | 人生系统 API 调用函数 | life-app |
| `api/ghost.ts` | 小鬼系统 API 调用函数 | ghost-app |
| `api/admin.ts` | 后管系统 API 调用函数 | admin-app |
| `hooks/` | 共享 React Hooks | 三端按需 |
| `utils/` | 格式化函数、常量定义、存储封装 | 三端全部 |

---

## 4. 路由设计

### 4.1 人生系统路由

```tsx
// life-app/src/App.tsx
import { createBrowserRouter, RouterProvider, Navigate } from 'react-router-dom';
import { useAuthStore } from './store/authStore';

// 路由守卫
function LifeGuard({ children }: { children: React.ReactNode }) {
  const token = useAuthStore((s) => s.accessToken);
  if (!token) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

const router = createBrowserRouter([
  {
    path: '/register',
    element: <Register />,
  },
  {
    path: '/login',
    element: <Login />,
  },
  {
    path: '/',
    element: <LifeGuard><Layout /></LifeGuard>,
    children: [
      { index: true, element: <Navigate to="/lifespan" replace /> },
      { path: 'lifespan', element: <Lifespan /> },
      { path: 'profile', element: <Profile /> },
      { path: 'merit-log', element: <MeritLog /> },
    ],
  },
]);
```

| 路径 | 页面 | 认证 | 说明 |
|------|------|------|------|
| /register | 注册页 | 无 | 注册并随机生成身份 |
| /login | 登录页 | 无 | 用户名密码登录 |
| /lifespan | 寿命查看 | 是 | 查看剩余寿命和身份 |
| /profile | 个人信息 | 是 | 查看完整个人信息 |
| /merit-log | 功德记录 | 是 | 查看功德变更历史 |

### 4.2 小鬼系统路由

| 路径 | 页面 | 认证 | 说明 |
|------|------|------|------|
| /login | 登录页 | 无 | 小鬼名密码登录 |
| /tasks | 待领取任务 | 是 | 浏览待领取的勾魂任务 |
| /my-tasks | 我的任务 | 是 | 已领取/已完成的任务 |
| /merit | 功德面板 | 是 | 查看功德值、等级、排名 |
| /merit-log | 功德记录 | 是 | 功德变更历史 |

### 4.3 后管系统路由

```tsx
// admin-app/src/App.tsx
const router = createBrowserRouter([
  {
    path: '/login',
    element: <Login />,
  },
  {
    path: '/',
    element: <AdminGuard><AdminLayout /></AdminGuard>,
    children: [
      { index: true, element: <Navigate to="/dashboard" replace /> },
      { path: 'dashboard', element: <Dashboard /> },

      // 用户管理
      { path: 'users', element: <UserList /> },
      { path: 'users/:id', element: <UserDetail /> },

      // 任务管理
      { path: 'tasks', element: <TaskList /> },

      // 小鬼管理
      { path: 'ghosts', element: <GhostList /> },
      { path: 'ghosts/:id', element: <GhostDetail /> },

      // 日志
      { path: 'logs/lifespan', element: <LifespanLog /> },
      { path: 'logs/merit', element: <MeritLog /> },

      // 身份配置（仅阎王）
      {
        path: 'identity-config',
        element: <RoleGuard role="yama"><IdentityConfig /></RoleGuard>,
      },
    ],
  },
]);
```

| 路径 | 页面 | 认证 | 权限 | 说明 |
|------|------|------|------|------|
| /login | 登录页 | 无 | — | 管理员登录 |
| /dashboard | 数据看板 | 是 | 阎王/判官 | 全局统计数据 |
| /users | 用户管理 | 是 | 阎王/判官 | 用户列表+筛选 |
| /users/:id | 用户详情 | 是 | 阎王/判官 | 单个用户详情 |
| /tasks | 任务管理 | 是 | 阎王/判官 | 勾魂任务列表 |
| /ghosts | 小鬼管理 | 是 | 阎王/判官 | 小鬼列表 |
| /ghosts/:id | 小鬼详情 | 是 | 阎王/判官 | 小鬼详情+任务记录 |
| /logs/lifespan | 寿命日志 | 是 | 阎王/判官 | 寿命变更记录 |
| /logs/merit | 功德日志 | 是 | 阎王/判官 | 功德变更记录 |
| /identity-config | 身份配置 | 是 | **仅阎王** | 身份概率/寿命范围配置 |

### 4.4 路由守卫

```tsx
// admin-app/src/components/RoleGuard.tsx
import { useAuthStore } from '../store/authStore';
import { Result } from 'antd';

// 角色守卫：限制只有特定角色才能访问
export function RoleGuard({
  role,
  children,
}: {
  role: 'yama' | 'judge';
  children: React.ReactNode;
}) {
  const currentRole = useAuthStore((s) => s.role);
  if (currentRole !== role) {
    return (
      <Result
        status="403"
        title="403"
        subTitle="抱歉，您没有权限访问此页面。"
      />
    );
  }
  return <>{children}</>;
}
```

### 4.5 懒加载

```tsx
// 使用 React.lazy + Suspense 实现路由级懒加载
const UserList = lazy(() => import('./pages/UserList'));
const GhostDetail = lazy(() => import('./pages/GhostDetail'));

// 在路由配置中
{
  path: 'users',
  element: <Suspense fallback={<Spin />}><UserList /></Suspense>,
}
```

---

## 5. 状态管理方案

### 5.1 认证状态（Zustand）

每个子系统有独立的 `authStore`，管理认证相关状态：

```typescript
// life-app/src/store/authStore.ts
import { create } from 'zustand';
import { persist } from 'zustand/middleware';

interface LifeUser {
  user_id: number;
  username: string;
  identity_type: number;
  lifespan: number;
  merit: number;
  status: number;
}

interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: LifeUser | null;
  setAuth: (tokens: { access_token: string; refresh_token: string }, user: LifeUser) => void;
  updateUser: (partial: Partial<LifeUser>) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      setAuth: (tokens, user) =>
        set({
          accessToken: tokens.access_token,
          refreshToken: tokens.refresh_token,
          user,
        }),
      updateUser: (partial) =>
        set((state) => ({
          user: state.user ? { ...state.user, ...partial } : null,
        })),
      logout: () =>
        set({
          accessToken: null,
          refreshToken: null,
          user: null,
        }),
    }),
    {
      name: 'life-auth', // localStorage key
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        user: state.user,
      }),
    }
  )
);
```

### 5.2 服务端状态（TanStack Query）

```typescript
// admin-app/src/hooks/useUsers.ts
import { useQuery } from '@tanstack/react-query';
import { adminApi } from '@yama/shared';

interface UserListParams {
  page?: number;
  page_size?: number;
  username?: string;
  identity_type?: number;
  status?: number;
}

export function useUserList(params: UserListParams) {
  return useQuery({
    queryKey: ['admin', 'users', params],
    queryFn: () => adminApi.getUsers(params),
    staleTime: 30_000,     // 30 秒内不重新请求
    placeholderData: (prev) => prev, // 翻页时保持上一页数据
  });
}
```

### 5.3 Mutation 与乐观更新

```typescript
// admin-app/src/hooks/useAdjustLifespan.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { adminApi } from '@yama/shared';
import { message } from 'antd';

export function useAdjustLifespan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ userId, delta, reason }: {
      userId: number;
      delta: number;
      reason: string;
    }) => adminApi.adjustLifespan(userId, delta, reason),

    onSuccess: (data, variables) => {
      message.success(`寿命调整成功：${data.lifespan_before} → ${data.lifespan_after}`);
      // 刷新用户列表和详情
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] });
      queryClient.invalidateQueries({ queryKey: ['admin', 'users', variables.userId] });
    },

    onError: (error: any) => {
      message.error(error.message || '调整失败');
    },
  });
}
```

---

## 6. 认证方案 (JWT)

### 6.1 Token 存储策略

| Token 类型 | 存储位置 | 理由 |
|-----------|---------|------|
| Access Token | localStorage（Zustand persist） | 需在 Axios 拦截器中同步读取，localStorage 可同步访问 |
| Refresh Token | localStorage（Zustand persist） | 同上 |

> **安全权衡**：localStorage 存在 XSS 风险。更安全的方案是 HttpOnly Cookie，但需要后端配合设置 Cookie 且需处理 CSRF。MVP 阶段使用 localStorage + XSS 防护（CSP 头、输入转义），生产环境可升级为 HttpOnly Cookie 方案。

### 6.2 Axios 拦截器

```typescript
// shared/src/api/client.ts
import axios, { AxiosRequestConfig, AxiosResponse } from 'axios';
import { storage } from '../utils/storage';

// 为每个子系统创建独立的 Axios 实例
export function createApiClient(baseURL: string, authStorageKey: string) {
  const client = axios.create({
    baseURL,
    timeout: 15_000,
    headers: { 'Content-Type': 'application/json' },
  });

  // 请求拦截器：自动附加 Token
  client.interceptors.request.use((config) => {
    const authData = storage.getAuth(authStorageKey);
    if (authData?.accessToken) {
      config.headers.Authorization = `Bearer ${authData.accessToken}`;
    }
    return config;
  });

  // 响应拦截器：统一处理错误 + Token 刷新
  let isRefreshing = false;
  let failedQueue: Array<{ resolve: Function; reject: Function }> = [];

  client.interceptors.response.use(
    (response: AxiosResponse) => {
      // 统一解包：后端返回 { code, message, data }
      const { code, message, data } = response.data;
      if (code === 0) {
        return data;  // 直接返回 data 字段
      }
      // 业务错误
      return Promise.reject(new ApiError(code, message));
    },
    async (error) => {
      const originalRequest = error.config;

      // 401：Token 过期 → 尝试刷新
      if (error.response?.status === 401 && !originalRequest._retry) {
        if (isRefreshing) {
          // 排队等待刷新完成
          return new Promise((resolve, reject) => {
            failedQueue.push({ resolve, reject });
          }).then((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`;
            return client(originalRequest);
          });
        }

        originalRequest._retry = true;
        isRefreshing = true;

        try {
          const authData = storage.getAuth(authStorageKey);
          const refreshResponse = await axios.post(`${baseURL}/refresh`, {
            refresh_token: authData.refreshToken,
          });
          const { access_token, refresh_token } = refreshResponse.data.data;
          storage.updateAuth(authStorageKey, { accessToken: access_token, refreshToken: refresh_token });

          // 处理排队的请求
          failedQueue.forEach(({ resolve }) => resolve(access_token));
          failedQueue = [];

          originalRequest.headers.Authorization = `Bearer ${access_token}`;
          return client(originalRequest);
        } catch (refreshError) {
          // 刷新失败 → 清除认证 → 跳转登录
          failedQueue.forEach(({ reject }) => reject(refreshError));
          failedQueue = [];
          storage.clearAuth(authStorageKey);
          window.location.href = '/login';
          return Promise.reject(refreshError);
        } finally {
          isRefreshing = false;
        }
      }

      // 其他错误
      const { code, message } = error.response?.data || {};
      return Promise.reject(new ApiError(code || 50001, message || '网络错误'));
    }
  );

  return client;
}

// 自定义错误类
export class ApiError extends Error {
  constructor(public code: number, message: string) {
    super(message);
    this.name = 'ApiError';
  }
}
```

### 6.3 认证流程图

```
                    ┌──────────────────┐
                    │   用户打开页面    │
                    └────────┬─────────┘
                             │
                    ┌────────▼─────────┐
                    │  读取 localStorage │
                    │  检查 Access Token │
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
       Token 存在        Token 不存在    Token 过期
              │              │              │
    ┌─────────▼─────┐  ┌────▼────┐  ┌──────▼──────┐
    │ 正常访问页面   │  │跳转登录页│  │自动刷新Token │
    └───────────────┘  └─────────┘  └──────┬──────┘
                                           │
                                    ┌──────▼──────┐
                                    │  刷新成功？   │
                                    └──┬───────┬──┘
                                  是   │       │ 否
                              ┌────────▼┐  ┌──▼──────────┐
                              │重发请求  │  │跳转登录页    │
                              └─────────┘  └─────────────┘
```

---

## 7. API 客户端封装

### 7.1 类型定义

```typescript
// shared/src/types/common.ts
export interface ApiResponse<T> {
  code: number;
  message: string;
  data: T;
  timestamp: string;
}

export interface PaginatedData<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// shared/src/types/life.ts
export interface LifeUser {
  user_id: number;
  username: string;
  identity_type: number;
  identity_description: string;
  lifespan: number;
  merit: number;
  status: number;
  status_description: string;
  created_at: string;
}

export interface RegisterResponse extends LifeUser {}

export interface LoginResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: LifeUser;
}
```

### 7.2 API 调用函数

```typescript
// shared/src/api/life.ts
import { createApiClient } from './client';
import type { LifeUser, LoginResponse, RegisterResponse } from '../types/life';

const client = createApiClient('/api/v1/life', 'life-auth');

export const lifeApi = {
  register: (username: string, password: string) =>
    client.post<never, RegisterResponse>('/register', { username, password }),

  login: (username: string, password: string) =>
    client.post<never, LoginResponse>('/login', { username, password }),

  getLifespan: () =>
    client.get<never, LifeUser>('/lifespan'),

  getProfile: () =>
    client.get<never, LifeUser>('/profile'),

  logout: () =>
    client.post<never, null>('/logout'),
};
```

---

## 8. 组件库与 UI 规范

### 8.1 Ant Design 使用规范

| 场景 | 组件 | 说明 |
|------|------|------|
| 数据表格 | Table / ProTable | 后管系统列表页，支持排序/筛选/分页 |
| 表单 | Form / ProForm | 登录/注册/调整寿命功德等表单 |
| 数据展示 | Statistic / Card | 看板统计卡片 |
| 反馈 | message / notification / Modal | 操作成功/失败提示、确认弹窗 |
| 导航 | Layout / Menu / Breadcrumb | 后管系统侧边栏导航 |
| 状态标签 | Tag / Badge | 用户状态、任务状态展示 |

### 8.2 常量映射

```typescript
// shared/src/utils/constants.ts

export const IDENTITY_TYPE_MAP = {
  1: { label: '人类', color: 'blue' },
  2: { label: '动物', color: 'green' },
  3: { label: '植物', color: 'olive' },
  4: { label: '微生物', color: 'orange' },
} as const;

export const USER_STATUS_MAP = {
  1: { label: '活跃', color: 'green' },
  2: { label: '待勾魂', color: 'orange' },
  3: { label: '已死亡', color: 'red' },
  4: { label: '封禁', color: 'default' },
} as const;

export const TASK_STATUS_MAP = {
  pending: { label: '待领取', color: 'blue' },
  claimed: { label: '已领取', color: 'orange' },
  completed: { label: '已完成', color: 'green' },
  failed: { label: '已失败', color: 'red' },
} as const;

export const ADMIN_ROLE_MAP = {
  yama: { label: '阎王', color: 'red' },
  judge: { label: '判官', color: 'blue' },
} as const;
```

### 8.3 主题配置

```typescript
// admin-app/src/theme.ts
import type { ThemeConfig } from 'antd';

export const theme: ThemeConfig = {
  token: {
    colorPrimary: '#722ed1',    // 紫色主色调（地府主题）
    borderRadius: 6,
    fontSize: 14,
  },
  components: {
    Table: {
      headerBg: '#fafafa',
      headerColor: '#1f1f1f',
      rowHoverBg: '#f6f0ff',
    },
  },
};
```

---

## 9. 构建与部署

### 9.1 开发环境

```bash
# 安装依赖
pnpm install

# 同时启动三端开发服务器
pnpm dev
# life-app  → http://localhost:3001
# ghost-app → http://localhost:3002
# admin-app → http://localhost:3003

# 单独启动某个 app
pnpm --filter @yama/life-app dev
```

### 9.2 Vite 配置

```typescript
// life-app/vite.config.ts
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@yama/shared': resolve(__dirname, '../shared/src'),
    },
  },
  server: {
    port: 3001,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  build: {
    outDir: 'dist',
    sourcemap: false,
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'antd-vendor': ['antd', '@ant-design/icons'],
        },
      },
    },
  },
});
```

### 9.3 生产构建

```bash
# 构建全部
pnpm build

# 构建结果
# packages/life-app/dist/   → 部署到 Nginx /life/*
# packages/ghost-app/dist/  → 部署到 Nginx /ghost/*
# packages/admin-app/dist/  → 部署到 Nginx /admin/*
```

### 9.4 Nginx 配置

```nginx
server {
    listen 80;
    server_name yama.example.com;

    # 人生系统
    location /life/ {
        alias /var/www/yama/life-app/dist/;
        try_files $uri $uri/ /life/index.html;
    }

    # 小鬼系统
    location /ghost/ {
        alias /var/www/yama/ghost-app/dist/;
        try_files $uri $uri/ /ghost/index.html;
    }

    # 后管系统
    location /admin/ {
        alias /var/www/yama/admin-app/dist/;
        try_files $uri $uri/ /admin/index.html;
    }

    # API 反向代理
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

### 9.5 Docker 化

```dockerfile
# 前端 Dockerfile（多阶段构建）
FROM node:20-slim AS builder
WORKDIR /app
RUN npm install -g pnpm
COPY pnpm-workspace.yaml package.json turbo.json ./
COPY packages/ ./packages/
RUN pnpm install --frozen-lockfile
RUN pnpm build

FROM nginx:alpine AS runtime
# 分别复制三端构建产物
COPY --from=builder /app/packages/life-app/dist /var/www/yama/life-app
COPY --from=builder /app/packages/ghost-app/dist /var/www/yama/ghost-app
COPY --from=builder /app/packages/admin-app/dist /var/www/yama/admin-app
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

---

## 附录：TypeScript 配置

```json
// tsconfig.base.json (根)
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": {
      "@yama/shared": ["./packages/shared/src"],
      "@yama/shared/*": ["./packages/shared/src/*"]
    }
  }
}
```

```json
// packages/life-app/tsconfig.json
{
  "extends": "../../tsconfig.base.json",
  "compilerOptions": {
    "outDir": "./dist",
    "types": ["vite/client"]
  },
  "include": ["src"]
}
```