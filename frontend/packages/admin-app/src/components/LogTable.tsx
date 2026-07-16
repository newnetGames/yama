import { useRef, useState } from 'react';
import {
  ProTable,
  type ActionType,
  type ProColumns,
} from '@ant-design/pro-components';
import { Button, DatePicker, Input, Space } from 'antd';
import { type Dayjs } from 'dayjs';
import type { LogQuery, PageResponse } from '@yama/shared';

interface LogTableProps<T> {
  fetcher: (
    q: LogQuery & { page: number; page_size: number }
  ) => Promise<PageResponse<T>>;
  columns: ProColumns<T>[];
  idLabel: string;
  idKey: 'user_id' | 'target_id';
  /** 锁定到指定 ID（如某用户），此时隐藏 ID 输入框并强制过滤。 */
  fixedId?: number;
}

/** 通用日志表格：自带「ID + 时间范围」筛选栏，复用查询逻辑。 */
export default function LogTable<T extends { id: number }>({
  fetcher,
  columns,
  idLabel,
  idKey,
  fixedId,
}: LogTableProps<T>) {
  const actionRef = useRef<ActionType>();
  const [id, setId] = useState<string>('');
  const [range, setRange] = useState<[Dayjs, Dayjs] | null>(null);

  const request = async (params: { current?: number; pageSize?: number }) => {
    const q: LogQuery & { page: number; page_size: number } = {
      page: params.current ?? 1,
      page_size: params.pageSize ?? 20,
    };
    if (fixedId !== undefined) q[idKey] = fixedId;
    else if (id) q[idKey] = Number(id);
    if (range) {
      q.start = range[0].format('YYYY-MM-DD');
      q.end = range[1].format('YYYY-MM-DD');
    }
    const data = await fetcher(q);
    return { data: data.items, total: data.total, success: true };
  };

  return (
    <>
      <Space style={{ marginBottom: 16, flexWrap: 'wrap' }}>
        {fixedId === undefined && (
          <Input
            placeholder={idLabel}
            value={id}
            onChange={(e) => setId(e.target.value)}
            style={{ width: 160 }}
            allowClear
          />
        )}
        <DatePicker.RangePicker
          value={range}
          onChange={(v) => setRange(v as [Dayjs, Dayjs] | null)}
        />
        <Button type="primary" onClick={() => actionRef.current?.reload()}>
          查询
        </Button>
        <Button
          onClick={() => {
            setId('');
            setRange(null);
            actionRef.current?.reload();
          }}
        >
          重置
        </Button>
      </Space>
      <ProTable<T>
        actionRef={actionRef}
        columns={columns}
        request={request}
        rowKey="id"
        search={false}
        pagination={{ showSizeChanger: true, showQuickJumper: true }}
        options={{ reload: true, density: true, setting: true }}
        toolBarRender={false}
      />
    </>
  );
}
