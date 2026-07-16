import { Navigate, Route, Routes } from 'react-router-dom';
import { useAuth } from '@yama/shared';
import Register from './pages/Register';
import Login from './pages/Login';
import Lifespan from './pages/Lifespan';

/** 路由守卫：未登录自动跳转 /login。 */
function RequireAuth({ children }: { children: JSX.Element }) {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Navigate to="/lifespan" replace />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route
        path="/lifespan"
        element={
          <RequireAuth>
            <Lifespan />
          </RequireAuth>
        }
      />
      <Route path="*" element={<Navigate to="/login" replace />} />
    </Routes>
  );
}
