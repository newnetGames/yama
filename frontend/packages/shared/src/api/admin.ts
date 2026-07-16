import { apiClient } from './client';
import { USER_STATUS_MAP } from '../utils/constants';
import type { PageResponse } from '../types/common';
import type { TokenResponse } from '../types/life';
import type {
  AdminLoginRequest,
  AdminUserListResponse,
  AdjustLifespanResult,
  AdjustRequest,
  DashboardStats,
  GhostDetailResponse,
  GhostListItem,
  LifespanLogItem,
  LogQuery,
  MeritAdjustResult,
  MeritLogItem,
  TaskListItem,
  UserListItem,
} from '../types/admin';

/** 管理员登录，返回令牌。 */
export function loginAdmin(data: AdminLoginRequest): Promise<TokenResponse> {
  return apiClient.post('/admin/login', data) as Promise<TokenResponse>;
}

/** 后管用户列表（支持状态/身份筛选）。 */
export async function getUsers(
  page = 1,
  page_size = 20,
  status?: number,
  identity_type?: number
): Promise<AdminUserListResponse> {
  const params: Record<string, unknown> = { page, page_size };
  if (status !== undefined) params.status = status;
  if (identity_type !== undefined) params.identity_type = identity_type;
  const data = (await apiClient.get('/admin/users', {
    params,
  })) as PageResponse<UserListItem>;
  const items = data.items.map((u) => ({
    ...u,
    status_name: USER_STATUS_MAP[u.status] ?? '未知',
  }));
  return { ...data, items };
}

/** 调整用户寿命（仅阎王）。 */
export function adjustLifespan(
  user_id: number,
  data: AdjustRequest
): Promise<AdjustLifespanResult> {
  return apiClient.put(
    `/admin/users/${user_id}/lifespan`,
    data
  ) as Promise<AdjustLifespanResult>;
}

/** 调整用户功德（仅阎王）。 */
export function adjustMerit(
  user_id: number,
  data: AdjustRequest
): Promise<MeritAdjustResult> {
  return apiClient.put(
    `/admin/users/${user_id}/merit`,
    data
  ) as Promise<MeritAdjustResult>;
}

/** 勾魂任务列表（支持状态筛选）。 */
export function getTasks(
  page = 1,
  page_size = 20,
  status?: string
): Promise<PageResponse<TaskListItem>> {
  const params: Record<string, unknown> = { page, page_size };
  if (status) params.status = status;
  return apiClient.get('/admin/tasks', { params }) as Promise<
    PageResponse<TaskListItem>
  >;
}

interface RawGhostItem {
  id: number;
  ghost_name: string;
  total_merit: number;
  level: number;
  status: number;
  created_at: string | null;
  completed_task_count?: number;
}

/** 小鬼列表（按功德倒序）。 */
export async function getGhosts(
  page = 1,
  page_size = 20
): Promise<PageResponse<GhostListItem>> {
  const data = (await apiClient.get('/admin/ghosts', {
    params: { page, page_size },
  })) as PageResponse<RawGhostItem>;
  const items: GhostListItem[] = data.items.map((g) => ({
    id: g.id,
    ghost_name: g.ghost_name,
    total_merit: g.total_merit,
    level: g.level,
    status: g.status,
    created_at: g.created_at,
    task_count: g.completed_task_count ?? 0,
  }));
  return { ...data, items };
}

interface RawGhostDetail {
  id: number;
  ghost_name: string;
  total_merit: number;
  level: number;
  status: number;
  completed_task_count?: number;
  tasks: PageResponse<TaskListItem>;
}

/** 小鬼详情（含任务记录）。 */
export async function getGhostDetail(
  id: number,
  page = 1,
  page_size = 20
): Promise<GhostDetailResponse> {
  const data = (await apiClient.get(`/admin/ghosts/${id}`, {
    params: { page, page_size },
  })) as RawGhostDetail;
  return {
    id: data.id,
    ghost_name: data.ghost_name,
    total_merit: data.total_merit,
    level: data.level,
    status: data.status,
    task_count: data.completed_task_count ?? 0,
    tasks: data.tasks,
  };
}

/** 寿命变更日志查询。 */
export function getLifespanLogs(
  filters: LogQuery
): Promise<PageResponse<LifespanLogItem>> {
  return apiClient.get('/admin/logs/lifespan', {
    params: filters as Record<string, unknown>,
  }) as Promise<PageResponse<LifespanLogItem>>;
}

/** 功德变更日志查询。 */
export function getMeritLogs(
  filters: LogQuery
): Promise<PageResponse<MeritLogItem>> {
  return apiClient.get('/admin/logs/merit', {
    params: filters as Record<string, unknown>,
  }) as Promise<PageResponse<MeritLogItem>>;
}

/** 数据看板统计。 */
export function getDashboard(): Promise<DashboardStats> {
  return apiClient.get('/admin/dashboard') as Promise<DashboardStats>;
}
