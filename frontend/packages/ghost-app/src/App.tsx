import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from '@yama/shared';
import Login from './pages/Login';
import TaskList from './pages/TaskList';
import MyTasks from './pages/MyTasks';
import Merit from './pages/Merit';
import BottomNav from './components/BottomNav';

/** 路由守卫：未登录自动跳转 /login。 */
function RequireAuth({ children }: { children: JSX.Element }) {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return children;
}

export default function App() {
  const { isAuthenticated } = useAuth();

  return (
    <>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/"
          element={
            <RequireAuth>
              <TaskList />
            </RequireAuth>
          }
        />
        <Route
          path="/tasks"
          element={
            <RequireAuth>
              <TaskList />
            </RequireAuth>
          }
        />
        <Route
          path="/my-tasks"
          element={
            <RequireAuth>
              <MyTasks />
            </RequireAuth>
          }
        />
        <Route
          path="/merit"
          element={
            <RequireAuth>
              <Merit />
            </RequireAuth>
          }
        />
        <Route path="*" element={<Navigate to="/tasks" replace />} />
      </Routes>
      {isAuthenticated && <BottomNav />}
    </>
  );
}
