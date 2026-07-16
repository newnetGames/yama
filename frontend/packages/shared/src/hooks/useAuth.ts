import { useCallback } from 'react';
import { create } from 'zustand';
import { namespacedKey } from '../storage';

/** 当前登录用户（人生系统视角）。 */
export interface AuthUser {
  user_id: number;
  username: string;
  identity_type: number;
  identity_name?: string;
  lifespan?: number;
  merit?: number;
  status?: number;
}

interface AuthState {
  token: string | null;
  user: AuthUser | null;
  _set: (token: string | null, user: AuthUser | null) => void;
}

// 按子系统命名空间隔离，避免 life/ghost/admin 在同 origin 下共用登录缓存
const TOKEN_KEY = namespacedKey('access_token');
const USER_KEY = namespacedKey('auth_user');

function loadToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

function loadUser(): AuthUser | null {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as AuthUser) : null;
  } catch {
    return null;
  }
}

const useAuthStore = create<AuthState>((set) => ({
  token: loadToken(),
  user: loadUser(),
  _set: (token, user) => {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
    if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
    else localStorage.removeItem(USER_KEY);
    set({ token, user });
  },
}));

/**
 * 认证 Hook：返回 { token, user, login, logout, isAuthenticated }。
 * 登录状态持久化于 localStorage，可在 Axios 拦截器中同步读取。
 */
export function useAuth() {
  const token = useAuthStore((s) => s.token);
  const user = useAuthStore((s) => s.user);
  const _set = useAuthStore((s) => s._set);

  const login = useCallback(
    (t: string, u: AuthUser) => _set(t, u),
    [_set]
  );
  const logout = useCallback(() => _set(null, null), [_set]);

  return {
    token,
    user,
    login,
    logout,
    isAuthenticated: !!token,
  };
}

export default useAuth;
