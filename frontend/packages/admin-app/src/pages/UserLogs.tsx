import { useNavigate, useParams } from 'react-router-dom';
import { Button, Tabs, Typography } from 'antd';
import {
  getLifespanLogs,
  getMeritLogs,
  type LifespanLogItem,
  type MeritLogItem,
} from '@yama/shared';
import LogTable from '../components/LogTable';
import { buildLifespanColumns } from './LifespanLog';
import { buildMeritColumns } from './MeritLog';

const { Title } = Typography;

/** 某人生用户的专属变更日志（寿命变更 + 功德变更）。 */
export default function UserLogs() {
  const { id } = useParams();
  const userId = Number(id);
  const navigate = useNavigate();

  return (
    <div>
      <Button
        style={{ marginBottom: 16 }}
        onClick={() => navigate('/users')}
      >
        ← 返回人生列表
      </Button>
      <Title level={4}>用户 #{userId} 的变更日志</Title>
      <Tabs
        items={[
          {
            key: 'lifespan',
            label: '寿命变更',
            children: (
              <LogTable<LifespanLogItem>
                fetcher={getLifespanLogs}
                columns={buildLifespanColumns()}
                idLabel="用户ID"
                idKey="user_id"
                fixedId={userId}
              />
            ),
          },
          {
            key: 'merit',
            label: '功德变更',
            children: (
              <LogTable<MeritLogItem>
                fetcher={(q) => getMeritLogs({ ...q, target_type: 'user' })}
                columns={buildMeritColumns()}
                idLabel="目标ID"
                idKey="target_id"
                fixedId={userId}
              />
            ),
          },
        ]}
      />
    </div>
  );
}
