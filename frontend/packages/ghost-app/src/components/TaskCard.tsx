import type { ReactNode } from 'react';
import { Card, Statistic, Tag, Typography } from 'antd';
import dayjs from 'dayjs';
import type { TaskResponse } from '@yama/shared';

const { Text } = Typography;

const STATUS_META: Record<string, { label: string; color: string }> = {
  pending: { label: '待领取', color: '#faad14' },
  claimed: { label: '进行中', color: '#1677ff' },
  completed: { label: '已完成', color: '#52c41a' },
  failed: { label: '已失败', color: '#ff4d4f' },
};

interface Props {
  task: TaskResponse;
  action?: ReactNode;
}

/** 任务卡片：按状态显示不同颜色边框，功德奖励突出。 */
export default function TaskCard({ task, action }: Props) {
  const meta = STATUS_META[task.status] ?? STATUS_META.pending;

  return (
    <Card
      size="small"
      style={{
        borderLeft: `4px solid ${meta.color}`,
        borderRadius: 10,
        marginBottom: 12,
      }}
      styles={{ body: { padding: 16 } }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <Text type="secondary">任务 #{task.id}</Text>
        <Tag color={meta.color}>{meta.label}</Tag>
      </div>

      <div style={{ margin: '8px 0' }}>
        <Text strong>目标：</Text>
        <Text>{task.user_username || `#${task.user_id}`}</Text>
      </div>

      <Statistic
        title="功德奖励"
        value={task.merit_reward}
        prefix="+"
        valueStyle={{ color: '#fa8c16', fontWeight: 700 }}
      />

      <div style={{ marginTop: 8 }}>
        <Text type="secondary" style={{ fontSize: 12 }}>
          创建：{task.created_at ? dayjs(task.created_at).format('YYYY-MM-DD HH:mm') : '-'}
        </Text>
      </div>

      {action && <div style={{ marginTop: 12 }}>{action}</div>}
    </Card>
  );
}
