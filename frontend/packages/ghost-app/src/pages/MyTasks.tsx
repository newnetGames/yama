import { useState, type CSSProperties } from 'react';
import { Button, Empty, Tabs, Spin, App } from 'antd';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ghostApi } from '@yama/shared';
import type { TaskResponse } from '@yama/shared';
import TaskCard from '../components/TaskCard';

const PAGE_WRAP: CSSProperties = {
  maxWidth: 640,
  margin: '0 auto',
  padding: '24px 16px 80px',
};

const TABS = [
  { key: 'claimed', label: '已领取' },
  { key: 'completed', label: '已完成' },
];

export default function MyTasks() {
  const queryClient = useQueryClient();
  const { message } = App.useApp();
  const [tab, setTab] = useState('claimed');

  const { data, isLoading } = useQuery({
    queryKey: ['ghost', 'my-tasks'],
    queryFn: () => ghostApi.getMyTasks(1, 100),
  });

  const completeMutation = useMutation({
    mutationFn: (taskId: number) => ghostApi.completeTask(taskId),
    onSuccess: (resp) => {
      message.success(`完成任务，功德已发放（${resp.message}）`);
      queryClient.invalidateQueries({ queryKey: ['ghost', 'my-tasks'] });
      queryClient.invalidateQueries({ queryKey: ['ghost', 'merit'] });
    },
    onError: (e: any) => message.error(e?.message || '完成失败'),
  });

  const items = (data?.items ?? []).filter((t) =>
    tab === 'claimed' ? t.status === 'claimed' : t.status === 'completed'
  );

  return (
    <div style={PAGE_WRAP}>
      <Spin spinning={isLoading}>
        <Tabs
          activeKey={tab}
          onChange={setTab}
        items={TABS.map((t) => ({
          key: t.key,
          label: t.label,
          children:
            items.length === 0 ? (
              <Empty description={tab === 'claimed' ? '暂无进行中的任务' : '暂无已完成任务'} />
            ) : (
              items.map((task: TaskResponse) => (
                <TaskCard
                  key={task.id}
                  task={task}
                  action={
                    tab === 'claimed' ? (
                      <Button
                        type="primary"
                        block
                        loading={completeMutation.isPending}
                        onClick={() => completeMutation.mutate(task.id)}
                      >
                        完成任务
                      </Button>
                    ) : undefined
                  }
                />
              ))
            ),
        }))}
        />
      </Spin>
    </div>
  );
}
