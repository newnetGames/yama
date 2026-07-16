import { useEffect, useState } from 'react';
import { PageContainer, ProCard } from '@ant-design/pro-components';
import { Card, Empty, Spin, Statistic } from 'antd';
import { getDashboard, IDENTITY_COLORS, type DashboardStats } from '@yama/shared';

export default function Dashboard() {
  const [data, setData] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboard()
      .then(setData)
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <Card><Spin /></Card>;
  if (!data) return <Card><Empty description="暂无数据" /></Card>;

  const stats = [
    { title: '总用户数', value: data.total_users },
    { title: '活跃用户', value: data.active_users },
    { title: '待领取任务', value: data.pending_tasks },
    { title: '小鬼总数', value: data.ghost_count },
  ];

  // 身份分布饼图（conic-gradient 实现，无需额外图表依赖）
  const total = data.identity_distribution.reduce((s, d) => s + d.count, 0) || 1;
  let acc = 0;
  const segs = data.identity_distribution.map((d) => {
    const start = (acc / total) * 100;
    acc += d.count;
    const end = (acc / total) * 100;
    return {
      ...d,
      start,
      end,
      color: IDENTITY_COLORS[d.identity_type] ?? '#999',
    };
  });
  const gradient = segs
    .map((s) => `${s.color} ${s.start}% ${s.end}%`)
    .join(', ');

  const maxCount = Math.max(1, ...data.daily_registrations.map((d) => d.count));

  return (
    <PageContainer title="数据看板">
      <ProCard gutter={16} wrap ghost style={{ marginBottom: 16 }}>
        {stats.map((s) => (
          <ProCard key={s.title} colSpan={{ xs: 24, sm: 12, md: 6 }} bordered>
            <Statistic title={s.title} value={s.value} />
          </ProCard>
        ))}
      </ProCard>

      <ProCard gutter={16} wrap ghost>
        <ProCard title="身份类型分布" colSpan={{ xs: 24, md: 10 }} bordered>
          <div style={{ display: 'flex', alignItems: 'center', gap: 24 }}>
            <div
              style={{
                width: 160,
                height: 160,
                borderRadius: '50%',
                background: `conic-gradient(${gradient})`,
                flexShrink: 0,
              }}
            />
            <div>
              {segs.map((s) => (
                <div
                  key={s.identity_type}
                  style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}
                >
                  <span
                    style={{
                      width: 12,
                      height: 12,
                      borderRadius: 2,
                      background: s.color,
                      display: 'inline-block',
                    }}
                  />
                  <span>
                    {s.identity_name}：{s.count}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </ProCard>

        <ProCard title="每日注册趋势（近 14 天）" colSpan={{ xs: 24, md: 14 }} bordered>
          <div
            style={{
              display: 'flex',
              alignItems: 'flex-end',
              gap: 6,
              height: 220,
            }}
          >
            {data.daily_registrations.map((d) => (
              <div
                key={d.date}
                style={{
                  flex: 1,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'flex-end',
                  height: '100%',
                }}
              >
                <span style={{ fontSize: 12, marginBottom: 4 }}>{d.count}</span>
                <div
                  title={`${d.date}: ${d.count}`}
                  style={{
                    width: '70%',
                    background: '#a8071a',
                    height: `${(d.count / maxCount) * 100}%`,
                    borderRadius: '4px 4px 0 0',
                  }}
                />
                <span
                  style={{
                    fontSize: 10,
                    color: 'rgba(0,0,0,0.45)',
                    marginTop: 4,
                    transform: 'rotate(-40deg)',
                    whiteSpace: 'nowrap',
                  }}
                >
                  {d.date.slice(5)}
                </span>
              </div>
            ))}
          </div>
        </ProCard>
      </ProCard>
    </PageContainer>
  );
}
