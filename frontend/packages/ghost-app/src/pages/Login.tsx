import { useState, type CSSProperties } from 'react';
import { Button, Card, Form, Input, App } from 'antd';
import { useNavigate } from 'react-router-dom';
import { ghostApi, useAuth } from '@yama/shared';
import type { GhostLoginRequest } from '@yama/shared';

const center: CSSProperties = {
  minHeight: '100vh',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  gap: 20,
  padding: 24,
  background: 'linear-gradient(160deg, #1a0b2e 0%, #2d1b4e 100%)',
};

export default function Login() {
  const [form] = Form.useForm<GhostLoginRequest>();
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const { message } = App.useApp();

  const onFinish = async (values: GhostLoginRequest) => {
    setLoading(true);
    try {
      const resp = await ghostApi.login(values);
      login(resp.access_token, {
        user_id: -1,
        username: values.ghost_name,
        identity_type: 0,
      });
      message.success('登录成功，欢迎回到地府');
      navigate('/tasks');
    } catch (e: any) {
      message.error(e?.message || '登录失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={center}>
      <Card
        title="阎王生死簿 · 小鬼登录"
        style={{ width: 380, maxWidth: '92vw', borderRadius: 14 }}
        styles={{ header: { fontSize: 18, textAlign: 'center' } }}
      >
        <Form form={form} layout="vertical" onFinish={onFinish} requiredMark={false}>
          <Form.Item
            name="ghost_name"
            label="小鬼名"
            rules={[{ required: true, message: '请输入小鬼名' }]}
          >
            <Input placeholder="请输入小鬼名" size="large" allowClear />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[{ required: true, message: '请输入密码' }]}
          >
            <Input.Password placeholder="请输入密码" size="large" />
          </Form.Item>
          <Button type="primary" htmlType="submit" size="large" block loading={loading}>
            登录
          </Button>
        </Form>
      </Card>
    </div>
  );
}
