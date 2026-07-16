import { useState, type CSSProperties } from 'react';
import { Button, Card, Form, Input, App } from 'antd';
import { Link, useNavigate } from 'react-router-dom';
import { lifeApi, useAuth } from '@yama/shared';
import type { LoginRequest } from '@yama/shared';

const center: CSSProperties = {
  minHeight: '100vh',
  display: 'flex',
  flexDirection: 'column',
  alignItems: 'center',
  justifyContent: 'center',
  gap: 16,
  padding: 24,
  background: 'linear-gradient(160deg, #1a0b2e 0%, #2d1b4e 100%)',
};

export default function Login() {
  const [form] = Form.useForm<LoginRequest>();
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();
  const { message } = App.useApp();

  const onFinish = async (values: LoginRequest) => {
    setLoading(true);
    try {
      const tokenResp = await lifeApi.login(values);
      // 先写入 token，使后续 getProfile 请求能带上 Authorization 头
      login(tokenResp.access_token, {
        user_id: -1,
        username: values.username,
        identity_type: 0,
      });
      // 登录只返回 Token，需再拉取个人资料填充认证状态
      const profile = await lifeApi.getProfile();
      login(tokenResp.access_token, {
        user_id: profile.id,
        username: profile.username,
        identity_type: profile.identity_type,
        identity_name: profile.identity_name,
        lifespan: profile.lifespan,
        merit: profile.merit,
        status: profile.status,
      });
      message.success('登录成功，欢迎回到地府');
      navigate('/lifespan');
    } catch (e: any) {
      message.error(e?.message || '登录失败');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={center}>
      <Card
        title="阎王生死簿 · 人生登录"
        style={{ width: 380, maxWidth: '92vw', borderRadius: 14 }}
        styles={{ header: { fontSize: 18, textAlign: 'center' } }}
      >
        <Form form={form} layout="vertical" onFinish={onFinish} requiredMark={false}>
          <Form.Item
            name="username"
            label="用户名"
            rules={[{ required: true, message: '请输入用户名' }]}
          >
            <Input placeholder="请输入用户名" size="large" allowClear />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[{ required: true, message: '请输入密码' }]}
          >
            <Input.Password placeholder="请输入密码" size="large" />
          </Form.Item>
          <Button
            type="primary"
            htmlType="submit"
            size="large"
            block
            loading={loading}
          >
            登录
          </Button>
        </Form>
        <div style={{ marginTop: 16, textAlign: 'center' }}>
          <span style={{ color: 'rgba(255,255,255,0.65)' }}>还没有地府身份？</span>
          <Link to="/register" style={{ color: '#b37feb', marginLeft: 4 }}>
            去投胎注册
          </Link>
        </div>
      </Card>
    </div>
  );
}
