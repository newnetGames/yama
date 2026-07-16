import { apiClient } from './client';
import type {
  LifespanResponse,
  LoginRequest,
  ProfileResponse,
  RegisterRequest,
  RegisterResponse,
  TokenResponse,
} from '../types/life';

/** 人生系统 API 调用集合。 */
export const lifeApi = {
  /** 注册并随机分配身份（不返回 Token，需配合 login 获取）。 */
  register: (data: RegisterRequest): Promise<RegisterResponse> =>
    apiClient.post('/life/register', data) as Promise<RegisterResponse>,

  /** 用户名密码登录，返回令牌。 */
  login: (data: LoginRequest): Promise<TokenResponse> =>
    apiClient.post('/life/login', data) as Promise<TokenResponse>,

  /** 查询当前用户寿命与身份（不含功德）。 */
  getLifespan: (): Promise<LifespanResponse> =>
    apiClient.get('/life/lifespan') as Promise<LifespanResponse>,

  /** 查询当前用户个人信息（含功德、身份、寿命）。 */
  getProfile: (): Promise<ProfileResponse> =>
    apiClient.get('/life/profile') as Promise<ProfileResponse>,
};

export default lifeApi;
