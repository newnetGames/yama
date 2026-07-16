import { ProTable, type ProColumns } from '@ant-design/pro-components';
import { Tag } from 'antd';
import { getTasks, type TaskListItem } from '@yama/shared';

const STATUS_MAP: Record<string, { text: string; color: string }> = {
  pending: { text: '待领取', color: 'orange' },
  claimed: { text: '进行中', color: 'blue' },
  completed: { text: '已完成', color: 'green' },
  failed: { text: '失败', color: 'red' },
};

export default function TaskList() {
  const columns: ProColumns<TaskListItem>[] = [
    { title: '任务ID', dataIndex: 'id', width: 90, search: false },
    { title: '目标用户', dataIndex: 'user_username', search: false },
    {
      title: '状态',
      dataIndex: 'status',
      valueType: 'select',
      valueEnum: Object.fromEntries(
        Object.entries(STATUS_MAP).map(([k, v]) => [k, { text: v.text }])
      ),
      render: (_, r) => (
        <Tag color={STATUS_MAP[r.status]?.color}>{STATUS_MAP[r.status]?.text}</Tag>
      ),
    },
    {
      title: '领取小鬼',
      dataIndex: 'ghost_id',
      search: false,
      render: (_, r) => (r.ghost_id != null ? `#${r.ghost_id}` : '—'),
    },
    {
      title: '功德奖励',
      dataIndex: 'merit_reward',
      search: false,
      sorter: (a, b) => a.merit_reward - b.merit_reward,
    },
    { title: '创建时间', dataIndex: 'created_at', valueType: 'dateTime', search: false },
    { title: '领取时间', dataIndex: 'claimed_at', valueType: 'dateTime', search: false },
    { title: '完成时间', dataIndex: 'completed_at', valueType: 'dateTime', search: false },
  ];

  return (
    <ProTable<TaskListItem>
      columns={columns}
      rowKey="id"
      search={{ labelWidth: 'auto' }}
      pagination={{ pageSize: 20, showSizeChanger: true }}
      request={async (params) => {
        const data = await getTasks(
          params.current ?? 1,
          params.pageSize ?? 20,
          params.status as string | undefined
        );
        return { data: data.items, total: data.total, success: true };
      }}
      toolBarRender={false}
    />
  );
}
