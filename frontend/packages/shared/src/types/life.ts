/** 人生用户注册请求。 */
export interface RegisterRequest {
  username: string;
  password: string;
}

/** 人生用户注册响应（含随机生成的身份信息）。 */
export interface RegisterResponse {
  id: number;
  username: string;
  identity_type: number;
  identity_name: string;
  lifespan: number;
  merit: number;
}

/** 当前用户寿命信息。 */
export interface LifespanResponse {
  lifespan: number;
  identity_type: number;
  identity_name: string;
}

/** 人生用户个人信息（含功德）。 */
export interface ProfileResponse {
  id: number;
  username: string;
  identity_type: number;
  identity_name: string;
  lifespan: number;
  merit: number;
  status: number;
}

/** 登录请求（小鬼/人生/管理员通用 username 字段）。 */
export interface LoginRequest {
  username: string;
  password: string;
}

/** 令牌响应。 */
export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}
