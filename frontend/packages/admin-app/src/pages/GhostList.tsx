import { ProTable, type ProColumns } from '@ant-design/pro-components';
import { Link, useNavigate } from 'react-router-dom';
import { Tag } from 'antd';
import { getGhosts, type GhostListItem } from '@yama/shared';

export default function GhostList() {
  const navigate = useNavigate();

  const columns: ProColumns<GhostListItem>[] = [
    { title: 'ID', dataIndex: 'id', width: 80, search: false },
    { title: '小鬼名', dataIndex: 'ghost_name', search: false },
    {
      title: '累计功德',
      dataIndex: 'total_merit',
      search: false,
      sorter: (a, b) => a.total_merit - b.total_merit,
    },
    {
      title: '等级',
      dataIndex: 'level',
      search: false,
      sorter: (a, b) => a.level - b.level,
    },
    {
      title: '状态',
      dataIndex: 'status',
      search: false,
      render: (_, r) => (
        <Tag color={r.status === 1 ? 'green' : 'red'}>
          {r.status === 1 ? '活跃' : '封禁'}
        </Tag>
      ),
    },
    { title: '完成任务数', dataIndex: 'task_count', search: false },
    { title: '创建时间', dataIndex: 'created_at', valueType: 'dateTime', search: false },
    {
      title: '操作',
      valueType: 'option',
      render: (_, r) => (
        <Link to={`/ghosts/${r.id}`}>查看详情</Link>
      ),
    },
  ];

  return (
    <ProTable<GhostListItem>
      columns={columns}
      rowKey="id"
      search={false}
      pagination={{ pageSize: 20, showSizeChanger: true }}
      request={async (params) => {
        const data = await getGhosts(params.current ?? 1, params.pageSize ?? 20);
        return { data: data.items, total: data.total, success: true };
      }}
      onRow={(r) => ({
        onDoubleClick: () => navigate(`/ghosts/${r.id}`),
      })}
      toolBarRender={false}
    />
  );
}
