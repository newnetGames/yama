import { useEffect, useState, type CSSProperties } from 'react';
import { App, Button, Card, Spin, Statistic, Tag } from 'antd';
import { useNavigate } from 'react-router-dom';
import { IDENTITY_COLORS, IDENTITY_MAP, lifeApi, useAuth } from '@yama/shared';
import type { ProfileResponse } from '@yama/shared';

const center: CSSProperties = {
  minHeight: '100vh',
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: 24,
  background: 'linear-gradient(160deg, #1a0b2e 0%, #2d1b4e 100%)',
};

export default function Lifespan() {
  const [data, setData] = useState<ProfileResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const { logout } = useAuth();
  const navigate = useNavigate();
  const { message } = App.useApp();

  useEffect(() => {
    lifeApi
      .getProfile()
      .then(setData)
      .catch((e: any) => message.error(e?.message || '加载失败'))
      .finally(() => setLoading(false));
  }, [message]);

  if (loading) {
    return (
      <div style={center}>
        <Spin size="large" />
      </div>
    );
  }
  if (!data) return null;

  const color = IDENTITY_COLORS[data.identity_type] ?? '#722ed1';
  const name = IDENTITY_MAP[data.identity_type] ?? '未知';

  return (
    <div style={center}>
      <Card
        bordered={false}
        style={{
          width: 460,
          maxWidth: '92vw',
          borderRadius: 16,
          background: `linear-gradient(135deg, ${color} 0%, ${color}cc 100%)`,
          color: '#fff',
          boxShadow: `0 12px 32px ${color}66`,
        }}
        styles={{ body: { padding: 28 } }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            marginBottom: 8,
          }}
        >
          <span style={{ opacity: 0.9, letterSpacing: 1 }}>种族</span>
          <Tag color="white" style={{ color, borderColor: '#fff', fontWeight: 600 }}>
            {name}
          </Tag>
        </div>

        <Statistic
          title={<span style={{ color: 'rgba(255,255,255,0.85)' }}>剩余寿命倒计时</span>}
          value={data.lifespan}
          suffix="天"
          valueStyle={{
            color: '#fff',
            fontSize: 72,
            fontWeight: 800,
            textShadow: '0 2px 12px rgba(0,0,0,0.25)',
          }}
        />

        <div
          style={{
            marginTop: 16,
            display: 'flex',
            gap: 12,
          }}
        >
          <Card
            size="small"
            style={{ flex: 1, background: 'rgba(255,255,255,0.16)', border: 'none', color: '#fff' }}
          >
            <Statistic
              title={<span style={{ color: 'rgba(255,255,255,0.85)' }}>功德值</span>}
              value={data.merit}
              valueStyle={{ color: '#fff', fontSize: 28, fontWeight: 700 }}
            />
          </Card>
          <Card
            size="small"
            style={{ flex: 1, background: 'rgba(255,255,255,0.16)', border: 'none', color: '#fff' }}
          >
            <Statistic
              title={<span style={{ color: 'rgba(255,255,255,0.85)' }}>用户名</span>}
              value={data.username}
              valueStyle={{ color: '#fff', fontSize: 20, fontWeight: 700 }}
            />
          </Card>
        </div>

        <div style={{ marginTop: 24, display: 'flex', gap: 12 }}>
          <Button
            block
            ghost
            style={{ color: '#fff', borderColor: 'rgba(255,255,255,0.5)' }}
            onClick={() => {
              logout();
              navigate('/login');
            }}
          >
            退出登录
          </Button>
        </div>
      </Card>
    </div>
  );
}
