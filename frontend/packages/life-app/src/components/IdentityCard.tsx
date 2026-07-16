import { Card, Tag, Typography } from 'antd';
import { IDENTITY_COLORS, IDENTITY_MAP } from '@yama/shared';
import type { RegisterResponse } from '@yama/shared';

const { Title, Text } = Typography;

interface Props {
  data: RegisterResponse;
}

/**
 * 身份卡片：注册成功后展示随机分配的身份，强调视觉冲击力。
 * 大字号身份名 + 突出的寿命数字 + 按身份类型配色。
 */
export default function IdentityCard({ data }: Props) {
  const color = IDENTITY_COLORS[data.identity_type] ?? '#722ed1';
  const name = IDENTITY_MAP[data.identity_type] ?? '未知';

  return (
    <Card
      bordered={false}
      style={{
        width: 420,
        maxWidth: '92vw',
        borderRadius: 16,
        background: `linear-gradient(135deg, ${color} 0%, ${color}cc 100%)`,
        color: '#fff',
        boxShadow: `0 12px 32px ${color}66`,
        overflow: 'hidden',
      }}
      styles={{ body: { padding: 28 } }}
    >
      <Text style={{ color: 'rgba(255,255,255,0.85)', letterSpacing: 2 }}>
        你已投胎为
      </Text>
      <Title
        level={1}
        style={{
          color: '#fff',
          margin: '4px 0 18px',
          fontSize: 52,
          fontWeight: 800,
          textShadow: '0 2px 12px rgba(0,0,0,0.25)',
        }}
      >
        {name}
      </Title>

      <div
        style={{
          display: 'flex',
          alignItems: 'baseline',
          gap: 8,
          background: 'rgba(255,255,255,0.16)',
          borderRadius: 12,
          padding: '16px 20px',
          marginBottom: 16,
        }}
      >
        <span style={{ fontSize: 64, fontWeight: 800, lineHeight: 1 }}>
          {data.lifespan}
        </span>
        <span style={{ fontSize: 20, opacity: 0.9 }}>天寿命</span>
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Tag color="white" style={{ color, borderColor: '#fff', fontWeight: 600 }}>
          ID #{data.id}
        </Tag>
        <Text style={{ color: 'rgba(255,255,255,0.9)' }}>
          初始功德 {data.merit}
        </Text>
      </div>
    </Card>
  );
}
