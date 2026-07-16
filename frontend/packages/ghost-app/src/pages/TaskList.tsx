import { useState, type CSSProperties } from 'react';
import { ProTable, type ProColumns } from '@ant-design/pro-components';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Button, Tag, App } from 'antd';
import dayjs from 'dayjs';
import { ghostApi } from '@yama/shared';
import type { TaskResponse } from '@yama/shared';

const PAGE_WRAP: CSSProperties = {
  maxWidth: 760,
  margin: '0 auto',
  padding: '24px 16px 80px',
};

export default function TaskList() {
  const queryClient = useQueryClient();
  const { message } = App.useApp();
  const [claimingId, setClaimingId] = useState<number | null>(null);

  const { data, isLoading } = useQuery({
    queryKey: ['ghost', 'pending-tasks'],
    queryFn: () => ghostApi.getPendingTasks(1, 50),
  });

  const claimMutation = useMutation({
    mutationFn: (taskId: number) => ghostApi.claimTask(taskId),
    onSuccess: () => {
      message.success('领取成功，快去勾魂吧');
      queryClient.invalidateQueries({ queryKey: ['ghost', 'pending-tasks'] });
    },
    onError: (e: any) => message.error(e?.message || '领取失败'),
    onSettled: () => setClaimingId(null),
  });

  const columns: ProColumns<TaskResponse>[] = [
    { title: '任务ID', dataIndex: 'id', width: 90 },
    {
      title: '目标用户',
      dataIndex: 'user_username',
      render: (_, r) => r.user_username || `#${r.user_id}`,
    },
    {
      title: '功德奖励',
      dataIndex: 'merit_reward',
      render: (_, r) => <Tag color="gold">+{r.merit_reward}</Tag>,
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      render: (_, r) =>
        r.created_at ? dayjs(r.created_at).format('YYYY-MM-DD HH:mm') : '-',
    },
    {
      title: '操作',
      valueType: 'option',
      width: 100,
      render: (_, r) => [
        <Button
          key="claim"
          type="primary"
          size="small"
          loading={claimingId === r.id}
          onClick={() => {
            setClaimingId(r.id);
            claimMutation.mutate(r.id);
          }}
        >
          领取
        </Button>,
      ],
    },
  ];

  return (
    <div style={PAGE_WRAP}>
      <ProTable<TaskResponse>
        rowKey="id"
        headerTitle="待领取勾魂任务"
        columns={columns}
        dataSource={data?.items ?? []}
        loading={isLoading}
        search={false}
        options={false}
        pagination={false}
        cardProps={{ bordered: false }}
      />
    </div>
  );
}
