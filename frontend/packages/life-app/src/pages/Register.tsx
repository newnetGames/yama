import { useState, type CSSProperties } from 'react';
import { Button, Card, Form, Input, App } from 'antd';
import { Link, useNavigate } from 'react-router-dom';
import { lifeApi, useAuth } from '@yama/shared';
import type { RegisterRequest, RegisterResponse } from '@yama/shared';
import IdentityCard from '../components/IdentityCard';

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

export default function Register() {
  const [form] = Form.useForm<RegisterRequest>();
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<RegisterResponse | null>(null);
  const { login } = useAuth();
  const navigate = useNavigate();
  const { message } = App.useApp();

  const onFinish = async (values: RegisterRequest) => {
    setLoading(true);
    try {
      const reg = await lifeApi.register(values);
      // 注册不返回 Token，自动登录以获取访问令牌并写入认证状态
      const tokenResp = await lifeApi.login(values);
      login(tokenResp.access_token, {
        user_id: reg.id,
        username: reg.username,
        identity_type: reg.identity_type,
        identity_name: reg.identity_name,
        lifespan: reg.lifespan,
        merit: reg.merit,
      });
      setResult(reg);
      message.success('注册成功，已为你随机分配身份');
    } catch (e: any) {
      message.error(e?.message || '注册失败');
    } finally {
      setLoading(false);
    }
  };

  if (result) {
    return (
      <div style={center}>
        <IdentityCard data={result} />
        <Button type="primary" size="large" onClick={() => navigate('/lifespan')}>
          查看我的寿命
        </Button>
        <Button
          ghost
          style={{ color: '#fff', borderColor: 'rgba(255,255,255,0.4)' }}
          onClick={() => {
            setResult(null);
            form.resetFields();
          }}
        >
          再注册一个身份
        </Button>
      </div>
    );
  }

  return (
    <div style={center}>
      <Card
        title="阎王生死簿 · 投胎注册"
        style={{ width: 380, maxWidth: '92vw', borderRadius: 14 }}
        styles={{ header: { fontSize: 18, textAlign: 'center' } }}
      >
        <Form form={form} layout="vertical" onFinish={onFinish} requiredMark={false}>
          <Form.Item
            name="username"
            label="用户名"
            rules={[
              { required: true, message: '请输入用户名' },
              { min: 2, max: 50, message: '用户名需 2-50 个字符' },
            ]}
          >
            <Input placeholder="请输入用户名" size="large" allowClear />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[
              { required: true, message: '请输入密码' },
              { min: 6, message: '密码至少 6 位' },
            ]}
          >
            <Input.Password placeholder="至少 6 位" size="large" />
          </Form.Item>
          <Button
            type="primary"
            htmlType="submit"
            size="large"
            block
            loading={loading}
          >
            注册并投胎
          </Button>
        </Form>
        <div style={{ marginTop: 16, textAlign: 'center' }}>
          <span style={{ color: 'rgba(255,255,255,0.65)' }}>已有地府身份？</span>
          <Link to="/login" style={{ color: '#b37feb', marginLeft: 4 }}>
            去登录
          </Link>
        </div>
      </Card>
    </div>
  );
}
