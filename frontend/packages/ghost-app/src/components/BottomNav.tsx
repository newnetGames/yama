import type { ReactNode } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { CloudServerOutlined, ProfileOutlined, TrophyOutlined } from '@ant-design/icons';
import { Flex, Typography } from 'antd';

const { Text } = Typography;

interface NavItem {
  key: string;
  label: string;
  icon: ReactNode;
}

const ITEMS: NavItem[] = [
  { key: '/tasks', label: '任务看板', icon: <CloudServerOutlined style={{ fontSize: 20 }} /> },
  { key: '/my-tasks', label: '我的任务', icon: <ProfileOutlined style={{ fontSize: 20 }} /> },
  { key: '/merit', label: '功德', icon: <TrophyOutlined style={{ fontSize: 20 }} /> },
];

/** 底部导航栏：任务看板 / 我的任务 / 功德。 */
export default function BottomNav() {
  const navigate = useNavigate();
  const location = useLocation();
  const active = ITEMS.find((i) => location.pathname.startsWith(i.key))?.key ?? '/tasks';

  return (
    <div
      style={{
        position: 'fixed',
        left: 0,
        right: 0,
        bottom: 0,
        height: 60,
        background: '#fff',
        borderTop: '1px solid #f0f0f0',
        display: 'flex',
        zIndex: 100,
        boxShadow: '0 -2px 8px rgba(0,0,0,0.04)',
      }}
    >
      {ITEMS.map((item) => {
        const isActive = active === item.key;
        return (
          <Flex
            key={item.key}
            flex={1}
            vertical
            align="center"
            justify="center"
            gap={2}
            onClick={() => navigate(item.key)}
            style={{
              cursor: 'pointer',
              color: isActive ? '#722ed1' : '#8c8c8c',
              fontWeight: isActive ? 600 : 400,
            }}
          >
            {item.icon}
            <Text style={{ fontSize: 12, color: 'inherit', lineHeight: 1 }}>{item.label}</Text>
          </Flex>
        );
      })}
    </div>
  );
}
