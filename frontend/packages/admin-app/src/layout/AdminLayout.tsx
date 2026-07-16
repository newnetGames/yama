import { useMemo } from 'react';
import { Outlet, useLocation, useNavigate, Link } from 'react-router-dom';
import { ProLayout } from '@ant-design/pro-components';
import { CrownOutlined, SafetyCertificateOutlined } from '@ant-design/icons';
import { useAdminAuth } from '../auth';

const MENU = [
  { path: '/dashboard', name: '数据看板' },
  { path: '/users', name: '人生模块' },
  { path: '/tasks', name: '勾魂任务' },
  { path: '/ghosts', name: '小鬼管理' },
  { path: '/logs/lifespan', name: '寿命日志' },
  { path: '/logs/merit', name: '功德日志' },
];

export default function AdminLayout() {
  const location = useLocation();
  const navigate = useNavigate();
  const { admin, isYama, logout } = useAdminAuth();

  const route = useMemo(
    () => ({
      path: '/',
      routes: MENU.map((m) => ({ path: m.path, name: m.name })),
    }),
    []
  );

  const roleText = admin?.role === 'yama' ? '阎王' : '判官';

  return (
    <ProLayout
      title="阎王殿"
      logo={<CrownOutlined style={{ fontSize: 22, color: '#a8071a' }} />}
      layout="side"
      fixedHeader
      fixSiderbar
      route={route}
      location={{ pathname: location.pathname }}
      menuItemRender={(item, dom) => (
        <Link to={item.path ?? '/'}>{dom}</Link>
      )}
      avatarProps={{
        icon: <SafetyCertificateOutlined />,
        title: admin ? `${admin.username}（${roleText}）` : '未登录',
        size: 'small',
      }}
      actionsRender={() => [
        <a
          key="logout"
          onClick={() => {
            logout();
            navigate('/login', { replace: true });
          }}
          style={{ color: 'rgba(0,0,0,0.65)' }}
        >
          退出
        </a>,
      ]}
      menuFooterRender={(props) =>
        props?.collapsed ? null : (
          <div style={{ padding: 12, fontSize: 12, color: 'rgba(0,0,0,0.45)' }}>
            {isYama
              ? '阎王权限：可读写（调整寿命/功德）'
              : '判官权限：仅只读（查看日志与列表）'}
          </div>
        )
      }
    >
      <Outlet />
    </ProLayout>
  );
}
