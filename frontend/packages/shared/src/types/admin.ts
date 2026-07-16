import type { PageResponse } from './common';
import type { TokenResponse } from './life';

/** 管理员登录请求。 */
export interface AdminLoginRequest {
  username: string;
  password: string;
}

/** 后管用户列表项。 */
export interface UserListItem {
  id: number;
  username: string;
  /** 明文密码（仅供后管查看，存在泄露风险）。 */
  password: string;
  identity_type: number;
  identity_name: string;
  lifespan: number;
  merit: number;
  status: number;
  status_name: string;
  created_at: string | null;
  /** 死亡时间（已死亡时记录）。 */
  death_time: string | null;
}

/** 后管用户列表响应。 */
export interface AdminUserListResponse {
  items: UserListItem[];
  total: number;
  page: number;
  page_size: number;
}

/** 勾魂任务列表项（后管）。 */
export interface TaskListItem {
  id: number;
  user_id: number;
  user_username: string;
  status: string;
  ghost_id: number | null;
  merit_reward: number;
  created_at: string | null;
  claimed_at: string | null;
  completed_at: string | null;
}

/** 小鬼列表项（后管）。 */
export interface GhostListItem {
  id: number;
  ghost_name: string;
  total_merit: number;
  level: number;
  status: number;
  created_at: string | null;
  task_count: number;
}

/** 小鬼详情（后管，含任务记录）。 */
export interface GhostDetailResponse {
  id: number;
  ghost_name: string;
  total_merit: number;
  level: number;
  status: number;
  task_count: number;
  tasks: PageResponse<TaskListItem>;
}

/** 寿命变更日志项。 */
export interface LifespanLogItem {
  id: number;
  user_id: number;
  change_type: string;
  change_amount: number;
  lifespan_before: number;
  lifespan_after: number;
  operator_name: string;
  reason: string;
  created_at: string | null;
}

/** 功德变更日志项。 */
export interface MeritLogItem {
  id: number;
  target_type: string;
  target_id: number;
  change_type: string;
  change_amount: number;
  merit_before: number;
  merit_after: number;
  task_id: number | null;
  operator_name: string;
  reason: string;
  created_at: string | null;
}

/** 寿命/功德调整请求（delta 可正可负）。 */
export interface AdjustRequest {
  delta: number;
  reason: string;
}

/** 寿命调整结果。 */
export interface AdjustLifespanResult {
  user_id: number;
  lifespan_before: number;
  lifespan_after: number;
  change_amount: number;
}

/** 功德调整结果。 */
export interface MeritAdjustResult {
  target_type: string;
  target_id: number;
  merit_before: number;
  merit_after: number;
  change_amount: number;
}

/** 数据看板统计。 */
export interface DashboardStats {
  total_users: number;
  active_users: number;
  pending_tasks: number;
  ghost_count: number;
  identity_distribution: {
    identity_type: number;
    identity_name: string;
    count: number;
  }[];
  daily_registrations: {
    date: string;
    count: number;
  }[];
}

/** 寿命/功德日志查询筛选条件。 */
export interface LogQuery {
  user_id?: number;
  target_type?: string;
  target_id?: number;
  start?: string;
  end?: string;
  page?: number;
  page_size?: number;
}

export type { TokenResponse };
