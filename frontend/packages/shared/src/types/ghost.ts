import type { PageResponse } from './common';

/** 小鬼登录请求。 */
export interface GhostLoginRequest {
  ghost_name: string;
  password: string;
}

/** 勾魂任务信息。 */
export interface TaskResponse {
  id: number;
  user_id: number;
  user_username: string;
  status: string;
  merit_reward: number;
  created_at: string;
  claimed_at: string | null;
  completed_at: string | null;
  ghost_id?: number | null;
}

/** 小鬼功德与排行。 */
export interface GhostMeritResponse {
  total_merit: number;
  level: number;
  rank: number;
}

/** 领取/完成任务响应。 */
export interface GhostClaimResponse {
  task_id: number;
  status: string;
  message: string;
}

/** 功德变更日志（小鬼端历史）。 */
export interface MeritLogResponse {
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
  created_at: string;
}

/** 分页任务列表类型别名。 */
export type TaskPage = PageResponse<TaskResponse>;
