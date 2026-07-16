import { create } from 'zustand';
import { namespacedKey } from '@yama/shared';

export type AdminRole = 'yama' | 'judge';

export interface AdminInfo {
  id: number;
  username: string;
  role: AdminRole;
}

interface AdminAuthState {
  token: string | null;
  admin: AdminInfo | null;
  login: (token: string, username: string) => void;
  logout: () => void;
}

// 与共享 apiClient 拦截器约定的令牌键保持一致（按子系统命名空间隔离），
// 确保请求自动携带 Authorization 头。
const TOKEN_KEY = namespacedKey('access_token');
const ADMIN_KEY = namespacedKey('admin_info');

function decodePayload(token: string): Record<string, unknown> | null {
  try {
    const seg = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    return JSON.parse(atob(seg));
  } catch {
    return null;
  }
}

function loadToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

function loadAdmin(): AdminInfo | null {
  try {
    const raw = localStorage.getItem(ADMIN_KEY);
    return raw ? (JSON.parse(raw) as AdminInfo) : null;
  } catch {
    return null;
  }
}

export const useAdminAuthStore = create<AdminAuthState>((set) => ({
  token: loadToken(),
  admin: loadAdmin(),
  login: (token, username) => {
    const payload = decodePayload(token);
    const role: AdminRole =
      payload?.role === 'yama' || payload?.role === 'judge'
        ? (payload.role as AdminRole)
        : 'judge';
    const admin: AdminInfo = {
      id: Number(payload?.sub ?? 0),
      username,
      role,
    };
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(ADMIN_KEY, JSON.stringify(admin));
    set({ token, admin });
  },
  logout: () => {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(ADMIN_KEY);
    set({ token: null, admin: null });
  },
}));

/** 管理员认证 Hook：派生 isAuthenticated / isYama。 */
export function useAdminAuth() {
  const token = useAdminAuthStore((s) => s.token);
  const admin = useAdminAuthStore((s) => s.admin);
  const login = useAdminAuthStore((s) => s.login);
  const logout = useAdminAuthStore((s) => s.logout);
  return {
    token,
    admin,
    login,
    logout,
    isAuthenticated: !!token,
    isYama: admin?.role === 'yama',
  };
}
