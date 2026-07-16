import type { CSSProperties } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card, List, Statistic, Tag, Typography } from 'antd';
import { ghostApi } from '@yama/shared';
import type { MeritLogResponse } from '@yama/shared';

const { Text } = Typography;

const PAGE_WRAP: CSSProperties = {
  maxWidth: 640,
  margin: '0 auto',
  padding: '24px 16px 80px',
};

const CHANGE_META: Record<string, { label: string; color: string }> = {
  task_complete: { label: '任务完成', color: 'green' },
  manual_adjust: { label: '手动调整', color: 'blue' },
};

export default function Merit() {
  const { data: merit, isLoading } = useQuery({
    queryKey: ['ghost', 'merit'],
    queryFn: () => ghostApi.getMerit(),
  });

  const { data: logs } = useQuery({
    queryKey: ['ghost', 'merit-logs'],
    queryFn: () => ghostApi.getMeritLogs(1, 30),
  });

  return (
    <div style={PAGE_WRAP}>
      <Card
        bordered={false}
        style={{
          borderRadius: 16,
          background: 'linear-gradient(135deg, #722ed1 0%, #9254de 100%)',
          color: '#fff',
          marginBottom: 16,
        }}
        styles={{ body: { padding: 24 } }}
      >
        <Statistic
          title={<span style={{ color: 'rgba(255,255,255,0.85)' }}>累计功德</span>}
          value={merit?.total_merit ?? 0}
          valueStyle={{
            color: '#fff',
            fontSize: 64,
            fontWeight: 800,
            textShadow: '0 2px 12px rgba(0,0,0,0.25)',
          }}
        />
        <div style={{ display: 'flex', gap: 12, marginTop: 12 }}>
          <Tag color="white" style={{ color: '#722ed1', fontWeight: 600, fontSize: 14 }}>
            第 {merit?.rank ?? '-'} 名
          </Tag>
          <Tag color="white" style={{ color: '#722ed1', fontWeight: 600, fontSize: 14 }}>
            等级 Lv.{merit?.level ?? '-'}
          </Tag>
        </div>
      </Card>

      <Card title="功德变更历史" bordered={false} style={{ borderRadius: 12 }}>
        <List
          loading={isLoading}
          dataSource={logs?.items ?? []}
          locale={{ emptyText: '暂无变更记录' }}
          renderItem={(log: MeritLogResponse) => {
            const meta = CHANGE_META[log.change_type] ?? {
              label: log.change_type,
              color: 'default',
            };
            return (
              <List.Item>
                <div style={{ width: '100%' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <Tag color={meta.color}>{meta.label}</Tag>
                    <Text
                      strong
                      style={{
                        color: log.change_amount >= 0 ? '#52c41a' : '#ff4d4f',
                      }}
                    >
                      {log.change_amount >= 0 ? '+' : ''}
                      {log.change_amount}
                    </Text>
                  </div>
                  <Text type="secondary" style={{ fontSize: 12 }}>
                    {log.reason || `任务 #${log.task_id ?? '-'}`} ·{' '}
                    {log.created_at
                      ? new Date(log.created_at).toLocaleString()
                      : ''}
                  </Text>
                </div>
              </List.Item>
            );
          }}
        />
      </Card>
    </div>
  );
}
