import { useRef, useState } from 'react';
import {
  ProTable,
  type ActionType,
  type ProColumns,
} from '@ant-design/pro-components';
import { useNavigate } from 'react-router-dom';
import { Button, Space, Tag } from 'antd';
import {
  getUsers,
  IDENTITY_COLORS,
  IDENTITY_MAP,
  USER_STATUS_MAP,
  type UserListItem,
} from '@yama/shared';
import { useAdminAuth } from '../auth';
import AdjustLifespanModal from '../components/AdjustLifespanModal';
import AdjustMeritModal from '../components/AdjustMeritModal';

const STATUS_COLORS: Record<number, string> = {
  1: 'green',
  2: 'orange',
  3: 'default',
  4: 'red',
};

function buildValueEnum(map: Record<number, string>) {
  return Object.fromEntries(
    Object.entries(map).map(([k, v]) => [k, { text: v }])
  );
}

/** 明文密码单元格：默认打码，点击“显示”才露出（避免误泄露）。 */
function PasswordCell({ value }: { value: string }) {
  const [show, setShow] = useState(false);
  if (!value) {
    return <span style={{ color: 'rgba(0,0,0,0.25)' }}>—</span>;
  }
  return (
    <Space size={4}>
      <span style={{ fontFamily: 'monospace' }}>
        {show ? value : '••••••'}
      </span>
      <Button type="link" size="small" onClick={() => setShow((s) => !s)}>
        {show ? '隐藏' : '显示'}
      </Button>
    </Space>
  );
}

export default function UserList() {
  const actionRef = useRef<ActionType>();
  const { isYama } = useAdminAuth();
  const navigate = useNavigate();
  const [target, setTarget] = useState<UserListItem | null>(null);
  const [modal, setModal] = useState<'lifespan' | 'merit' | null>(null);

  const columns: ProColumns<UserListItem>[] = [
    { title: 'ID', dataIndex: 'id', width: 80, search: false },
    { title: '用户名', dataIndex: 'username', search: false },
    {
      title: '人生钥匙',
      dataIndex: 'password',
      search: false,
      render: (_, r) => <PasswordCell value={r.password} />,
    },
    {
      title: '身份',
      dataIndex: 'identity_type',
      valueType: 'select',
      valueEnum: buildValueEnum(IDENTITY_MAP),
      render: (_, r) => (
        <Tag color={IDENTITY_COLORS[r.identity_type]}>
          {r.identity_name || IDENTITY_MAP[r.identity_type] || r.identity_type}
        </Tag>
      ),
    },
    {
      title: '寿命(天)',
      dataIndex: 'lifespan',
      search: false,
      sorter: (a, b) => a.lifespan - b.lifespan,
    },
    {
      title: '功德',
      dataIndex: 'merit',
      search: false,
      sorter: (a, b) => a.merit - b.merit,
    },
    {
      title: '状态',
      dataIndex: 'status',
      valueType: 'select',
      valueEnum: buildValueEnum(USER_STATUS_MAP),
      render: (_, r) => (
        <Tag color={STATUS_COLORS[r.status]}>{r.status_name}</Tag>
      ),
    },
    { title: '诞生时间', dataIndex: 'created_at', valueType: 'dateTime', search: false },
    {
      title: '死亡时间',
      dataIndex: 'death_time',
      valueType: 'dateTime',
      search: false,
      render: (_, r) =>
        r.death_time ? (
          r.death_time
        ) : (
          <span style={{ color: 'rgba(0,0,0,0.25)' }}>—</span>
        ),
    },
    {
      title: '操作',
      valueType: 'option',
      width: 180,
      render: (_, r) => (
        <Space>
          <Button
            type="link"
            size="small"
            onClick={() => navigate(`/users/${r.id}/logs`)}
          >
            日志
          </Button>
          {isYama && (
            <>
              <Button
                type="link"
                size="small"
                onClick={() => {
                  setTarget(r);
                  setModal('lifespan');
                }}
              >
                调整寿命
              </Button>
              <Button
                type="link"
                size="small"
                onClick={() => {
                  setTarget(r);
                  setModal('merit');
                }}
              >
                调整功德
              </Button>
            </>
          )}
        </Space>
      ),
    },
  ];

  return (
    <>
      <ProTable<UserListItem>
        actionRef={actionRef}
        columns={columns}
        rowKey="id"
        search={{ labelWidth: 'auto' }}
        pagination={{ pageSize: 20, showSizeChanger: true }}
        request={async (params) => {
          const identity_type = params.identity_type
            ? Number(params.identity_type)
            : undefined;
          const status = params.status ? Number(params.status) : undefined;
          const data = await getUsers(
            params.current ?? 1,
            params.pageSize ?? 20,
            status,
            identity_type
          );
          return { data: data.items, total: data.total, success: true };
        }}
        toolBarRender={false}
      />
      {target && modal === 'lifespan' && (
        <AdjustLifespanModal
          open
          user={target}
          onClose={() => {
            setTarget(null);
            setModal(null);
          }}
          onSuccess={() => {
            setTarget(null);
            setModal(null);
            actionRef.current?.reload();
          }}
        />
      )}
      {target && modal === 'merit' && (
        <AdjustMeritModal
          open
          user={target}
          onClose={() => {
            setTarget(null);
            setModal(null);
          }}
          onSuccess={() => {
            setTarget(null);
            setModal(null);
            actionRef.current?.reload();
          }}
        />
      )}
    </>
  );
}
