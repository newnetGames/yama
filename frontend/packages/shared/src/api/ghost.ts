import { apiClient } from './client';
import type { PageResponse } from '../types/common';
import type { TokenResponse } from '../types/life';
import type {
  GhostClaimResponse,
  GhostLoginRequest,
  GhostMeritResponse,
  MeritLogResponse,
  TaskResponse,
} from '../types/ghost';

/** 小鬼系统 API 调用集合。 */
export const ghostApi = {
  /** 小鬼名 + 密码登录（username 字段传 ghost_name）。 */
  login: (data: GhostLoginRequest): Promise<TokenResponse> =>
    apiClient.post('/ghost/login', {
      username: data.ghost_name,
      password: data.password,
    }) as Promise<TokenResponse>,

  /** 待领取任务看板。 */
  getPendingTasks: (
    page = 1,
    page_size = 20
  ): Promise<PageResponse<TaskResponse>> =>
    apiClient.get('/ghost/tasks', { params: { page, page_size } }) as Promise<
      PageResponse<TaskResponse>
    >,

  /** 领取勾魂任务。 */
  claimTask: (task_id: number): Promise<GhostClaimResponse> =>
    apiClient.post(`/ghost/tasks/${task_id}/claim`) as Promise<GhostClaimResponse>,

  /** 完成勾魂任务（发放功德）。 */
  completeTask: (task_id: number): Promise<GhostClaimResponse> =>
    apiClient.post(`/ghost/tasks/${task_id}/complete`) as Promise<GhostClaimResponse>,

  /** 我的任务列表。 */
  getMyTasks: (
    page = 1,
    page_size = 20
  ): Promise<PageResponse<TaskResponse>> =>
    apiClient.get('/ghost/my-tasks', { params: { page, page_size } }) as Promise<
      PageResponse<TaskResponse>
    >,

  /** 小鬼功德 / 等级 / 排行。 */
  getMerit: (): Promise<GhostMeritResponse> =>
    apiClient.get('/ghost/merit') as Promise<GhostMeritResponse>,

  /** 小鬼自身功德变更历史。 */
  getMeritLogs: (
    page = 1,
    page_size = 20
  ): Promise<PageResponse<MeritLogResponse>> =>
    apiClient.get('/ghost/merit-logs', {
      params: { page, page_size },
    }) as Promise<PageResponse<MeritLogResponse>>,
};

export default ghostApi;
