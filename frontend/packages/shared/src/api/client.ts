import axios, { AxiosError, AxiosInstance, AxiosResponse } from 'axios';
import { namespacedKey } from '../storage';

/** 统一业务错误（后端 code !== 0 或网络错误）。 */
export class ApiError extends Error {
  code: number;
  constructor(code: number, message: string) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
  }
}

// 按子系统命名空间隔离，避免 life/ghost/admin 在同 origin 下共用登录缓存
const TOKEN_KEY = namespacedKey('access_token');

/** 共享 Axios 实例：baseURL=/api/v1，统一携带 Token 与错误解包。 */
export const apiClient: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
});

// 请求拦截器：从 localStorage 读取 access_token，附加 Authorization 头。
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers = config.headers ?? {};
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

/**
 * 未授权（令牌过期/无效）处理器。由各子系统在启动时注册，用于弹出提示并跳转登录页。
 * 未注册时回退到旧的 /register 跳转逻辑，保持对 life/ghost 的兼容。
 */
let unauthorizedHandler: (() => void) | null = null;
export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

// 响应拦截器：code !== 0 抛错；401 清除 Token 并触发未授权处理。
apiClient.interceptors.response.use(
  (response: AxiosResponse) => {
    const body = response.data;
    if (body && typeof body.code === 'number' && body.code !== 0) {
      return Promise.reject(new ApiError(body.code, body.message || '请求失败'));
    }
    // 解包，直接返回内层 data
    return body?.data;
  },
  (error: AxiosError) => {
    if (error.response?.status === 401) {
      localStorage.removeItem(TOKEN_KEY);
      if (unauthorizedHandler) {
        unauthorizedHandler();
      } else {
        // 回退逻辑：未注册处理器时跳转到各子系统的注册/登录页（兼容旧行为）。
        const basePath =
          (typeof import.meta !== 'undefined' && import.meta.env?.BASE_URL) || '';
        if (window.location.pathname !== `${basePath}register`) {
          window.location.href = `${basePath}register`;
        }
      }
    }
    const body = error.response?.data as { code?: number; message?: string } | undefined;
    const code = body?.code ?? error.response?.status ?? 50001;
    const message = body?.message ?? error.message ?? '网络错误';
    return Promise.reject(new ApiError(code, message));
  }
);

export default apiClient;
