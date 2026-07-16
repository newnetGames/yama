"""寿命系统请求/响应 Schema。"""

from pydantic import BaseModel, Field


class LifespanResponse(BaseModel):
    """当前用户寿命信息。"""

    lifespan: int = Field(description="剩余寿命（天）")
    identity_type: int = Field(description="身份类型：1=人类 2=动物 3=植物 4=微生物")
    identity_name: str = Field(description="身份中文名")


class LifespanAdjustRequest(BaseModel):
    """管理员调整寿命请求。"""

    delta: int = Field(description="寿命变化量：负数减少，正数增加")
    reason: str = Field(min_length=1, max_length=255, description="调整原因（必填，用于审计）")
