"""认证相关请求/响应 Schema。"""

from typing import Literal

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    """人生用户注册请求。"""

    username: str = Field(min_length=2, max_length=50, description="用户名（2-50 字符）")
    password: str = Field(min_length=6, max_length=100, description="密码（6-100 字符）")


class LoginRequest(BaseModel):
    """通用登录请求（小鬼登录时 username 字段传小鬼名）。"""

    username: str = Field(description="用户名 / 小鬼名 / 管理员用户名")
    password: str = Field(description="密码")


class RegisterResponse(BaseModel):
    """注册成功响应（含随机生成的身份信息）。"""

    id: int = Field(description="用户ID")
    username: str = Field(description="用户名")
    identity_type: int = Field(description="身份类型：1=人类 2=动物 3=植物 4=微生物")
    identity_name: str = Field(description="身份中文名")
    lifespan: int = Field(description="初始寿命（天）")
    merit: int = Field(default=0, description="初始功德值")


class TokenResponse(BaseModel):
    """令牌响应。"""

    access_token: str = Field(description="访问令牌")
    refresh_token: str = Field(description="刷新令牌")
    token_type: Literal["bearer"] = Field(default="bearer", description="令牌类型")
    expires_in: int = Field(description="访问令牌有效期（秒）")
