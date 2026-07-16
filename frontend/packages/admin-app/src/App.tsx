import { useEffect } from 'react';
import { App as AntApp } from 'antd';
import { Navigate, Route, Routes, useNavigate } from 'react-router-dom';
import { setUnauthorizedHandler } from '@yama/shared';
import { useAdminAuth } from './auth';
import AdminLayout from './layout/AdminLayout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import UserList from './pages/UserList';
import TaskList from './pages/TaskList';
import GhostList from './pages/GhostList';
import GhostDetail from './pages/GhostDetail';
import LifespanLog from './pages/LifespanLog';
import MeritLog from './pages/MeritLog';
import UserLogs from './pages/UserLogs';

/** 路由守卫：未登录跳转 /login。 */
function RequireAdmin({ children }: { children: JSX.Element }) {
  const { isAuthenticated } = useAdminAuth();
  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

export default function App() {
  const navigate = useNavigate();
  const { message } = AntApp.useApp();
  const { logout } = useAdminAuth();

  // 令牌过期/无效时：清除登录态、提示并跳转登录页。
  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (window.location.pathname.endsWith('/login')) return;
      logout();
      message.warning('登录已过期，请重新登录');
      navigate('/login', { replace: true });
    });
    return () => setUnauthorizedHandler(null);
  }, [message, navigate, logout]);

  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route
        path="/"
        element={
          <RequireAdmin>
            <AdminLayout />
          </RequireAdmin>
        }
      >
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/users" element={<UserList />} />
        <Route path="/users/:id/logs" element={<UserLogs />} />
        <Route path="/tasks" element={<TaskList />} />
        <Route path="/ghosts" element={<GhostList />} />
        <Route path="/ghosts/:id" element={<GhostDetail />} />
        <Route path="/logs/lifespan" element={<LifespanLog />} />
        <Route path="/logs/merit" element={<MeritLog />} />
      </Route>
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}
