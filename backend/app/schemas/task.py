"""勾魂任务请求/响应 Schema。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TaskResponse(BaseModel):
    """勾魂任务信息。"""

    id: int = Field(description="任务ID")
    user_id: int = Field(description="目标用户ID")
    user_username: str = Field(default="", description="目标用户名")
    status: str = Field(description="任务状态：pending/claimed/completed/failed")
    ghost_id: Optional[int] = Field(default=None, description="领取小鬼ID")
    merit_reward: int = Field(description="功德奖励")
    created_at: Optional[datetime] = Field(default=None, description="创建时间")
    claimed_at: Optional[datetime] = Field(default=None, description="领取时间")
    completed_at: Optional[datetime] = Field(default=None, description="完成时间")


class ClaimResponse(BaseModel):
    """领取/完成任务响应。"""

    task_id: int = Field(description="任务ID")
    status: str = Field(description="任务当前状态")
    message: str = Field(description="提示信息")
