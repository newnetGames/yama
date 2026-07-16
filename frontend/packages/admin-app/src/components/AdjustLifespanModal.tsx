import { useState } from 'react';
import { App, Form, Input, InputNumber, Modal } from 'antd';
import { adjustLifespan } from '@yama/shared';
import type { UserListItem } from '@yama/shared';

interface Props {
  open: boolean;
  user: UserListItem;
  onClose: () => void;
  onSuccess: () => void;
}

export default function AdjustLifespanModal({
  open,
  user,
  onClose,
  onSuccess,
}: Props) {
  const [form] = Form.useForm();
  const { message } = App.useApp();
  const [loading, setLoading] = useState(false);

  const onOk = async () => {
    const v = await form.validateFields();
    setLoading(true);
    try {
      await adjustLifespan(user.id, { delta: v.delta, reason: v.reason });
      message.success('寿命调整成功');
      onSuccess();
    } catch (e: any) {
      message.error(e?.message || '调整失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      title={`调整寿命 · ${user.username}`}
      open={open}
      onOk={onOk}
      onCancel={onClose}
      confirmLoading={loading}
      okText="提交"
      cancelText="取消"
      destroyOnClose
    >
      <p style={{ color: 'rgba(0,0,0,0.45)' }}>
        当前寿命：{user.lifespan} 天（增减值可正可负，归零将触发勾魂）
      </p>
      <Form form={form} layout="vertical">
        <Form.Item
          name="delta"
          label="寿命增减值（天）"
          rules={[{ required: true, message: '请输入增减值' }]}
        >
          <InputNumber
            style={{ width: '100%' }}
            min={-100000}
            max={100000}
            placeholder="正数增加，负数减少"
          />
        </Form.Item>
        <Form.Item
          name="reason"
          label="调整原因"
          rules={[{ required: true, message: '请填写调整原因（用于审计）' }]}
        >
          <Input.TextArea
            rows={3}
            maxLength={255}
            placeholder="调整原因（必填）"
          />
        </Form.Item>
      </Form>
    </Modal>
  );
}
