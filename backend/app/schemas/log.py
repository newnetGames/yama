"""日志查询响应 Schema。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class LifespanLogResponse(BaseModel):
    """寿命变更日志。"""

    id: int = Field(description="日志ID")
    user_id: int = Field(description="用户ID")
    change_type: str = Field(description="变更类型：daily_decay / manual_adjust")
    change_amount: int = Field(description="变更数量（正数=增加，负数=减少）")
    lifespan_before: int = Field(description="变更前寿命")
    lifespan_after: int = Field(description="变更后寿命")
    operator_name: str = Field(default="", description="操作者名（系统操作为空串）")
    reason: str = Field(default="", description="变更原因")
    created_at: Optional[datetime] = Field(default=None, description="创建时间")


class MeritLogResponse(BaseModel):
    """功德变更日志。"""

    id: int = Field(description="日志ID")
    target_type: str = Field(description="目标类型：user / ghost")
    target_id: int = Field(description="目标ID")
    change_type: str = Field(description="变更类型：task_complete / manual_adjust")
    change_amount: int = Field(description="变更数量（正数=增加，负数=减少）")
    merit_before: int = Field(description="变更前功德")
    merit_after: int = Field(description="变更后功德")
    task_id: Optional[int] = Field(default=None, description="关联任务ID")
    operator_name: str = Field(default="", description="操作者名（系统操作为空串）")
    reason: str = Field(default="", description="变更原因")
    created_at: Optional[datetime] = Field(default=None, description="创建时间")
