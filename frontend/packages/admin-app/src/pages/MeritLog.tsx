import { Tag } from 'antd';
import { type ProColumns } from '@ant-design/pro-components';
import { getMeritLogs, type MeritLogItem } from '@yama/shared';
import LogTable from '../components/LogTable';

const CHANGE_TYPE_NAMES: Record<string, string> = {
  task_complete: '任务完成',
  manual_adjust: '手动调整',
};

const CHANGE_COLORS: Record<string, string> = {
  task_complete: 'green',
  manual_adjust: 'volcano',
};

export function buildMeritColumns(): ProColumns<MeritLogItem>[] {
  return [
    { title: '日志ID', dataIndex: 'id', width: 90, search: false },
    { title: '目标类型', dataIndex: 'target_type', search: false },
    { title: '目标ID', dataIndex: 'target_id', search: false },
    {
      title: '变更类型',
      dataIndex: 'change_type',
      search: false,
      render: (_, r) => (
        <Tag color={CHANGE_COLORS[r.change_type]}>
          {CHANGE_TYPE_NAMES[r.change_type] || r.change_type}
        </Tag>
      ),
    },
    {
      title: '变更量',
      dataIndex: 'change_amount',
      search: false,
      render: (_, r) => (
        <span style={{ color: r.change_amount >= 0 ? '#cf1322' : '#389e0d' }}>
          {r.change_amount >= 0 ? `+${r.change_amount}` : r.change_amount}
        </span>
      ),
    },
    { title: '变更前', dataIndex: 'merit_before', search: false },
    { title: '变更后', dataIndex: 'merit_after', search: false },
    { title: '任务ID', dataIndex: 'task_id', search: false },
    { title: '操作者', dataIndex: 'operator_name', search: false },
    { title: '原因', dataIndex: 'reason', search: false, ellipsis: true },
    { title: '时间', dataIndex: 'created_at', valueType: 'dateTime', search: false },
  ];
}

export default function MeritLog() {
  return (
    <LogTable<MeritLogItem>
      fetcher={getMeritLogs}
      columns={buildMeritColumns()}
      idLabel="目标ID"
      idKey="target_id"
    />
  );
}
