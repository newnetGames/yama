import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, Descriptions, Table, Tag, App } from 'antd';
import { getGhostDetail, type GhostDetailResponse, type TaskListItem } from '@yama/shared';

const TASK_STATUS: Record<string, { text: string; color: string }> = {
  pending: { text: '待领取', color: 'orange' },
  claimed: { text: '进行中', color: 'blue' },
  completed: { text: '已完成', color: 'green' },
  failed: { text: '失败', color: 'red' },
};

const taskColumns = [
  { title: '任务ID', dataIndex: 'id', width: 90 },
  { title: '目标用户', dataIndex: 'user_username' },
  {
    title: '状态',
    dataIndex: 'status',
    render: (s: string) => (
      <Tag color={TASK_STATUS[s]?.color}>{TASK_STATUS[s]?.text}</Tag>
    ),
  },
  { title: '功德奖励', dataIndex: 'merit_reward' },
  { title: '创建时间', dataIndex: 'created_at' },
  { title: '完成时间', dataIndex: 'completed_at' },
];

export default function GhostDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { message } = App.useApp();
  const [detail, setDetail] = useState<GhostDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    getGhostDetail(Number(id))
      .then(setDetail)
      .catch((e: any) => message.error(e?.message || '加载失败'))
      .finally(() => setLoading(false));
  }, [id, message]);

  if (!detail) {
    return <Card loading={loading}>未找到小鬼信息</Card>;
  }

  return (
    <Card
      title={`小鬼详情 · ${detail.ghost_name}`}
      extra={<a onClick={() => navigate('/ghosts')}>返回列表</a>}
      loading={loading}
    >
      <Descriptions bordered column={2} style={{ marginBottom: 24 }}>
        <Descriptions.Item label="小鬼ID">{detail.id}</Descriptions.Item>
        <Descriptions.Item label="状态">
          <Tag color={detail.status === 1 ? 'green' : 'red'}>
            {detail.status === 1 ? '活跃' : '封禁'}
          </Tag>
        </Descriptions.Item>
        <Descriptions.Item label="累计功德">{detail.total_merit}</Descriptions.Item>
        <Descriptions.Item label="等级">Lv.{detail.level}</Descriptions.Item>
        <Descriptions.Item label="完成任务数">{detail.task_count}</Descriptions.Item>
      </Descriptions>

      <Table<TaskListItem>
        title={() => '任务记录'}
        rowKey="id"
        columns={taskColumns}
        dataSource={detail.tasks.items}
        pagination={{
          total: detail.tasks.total,
          pageSize: detail.tasks.page_size,
          current: detail.tasks.page,
          showSizeChanger: true,
        }}
      />
    </Card>
  );
}
