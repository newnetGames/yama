"""功德系统与后管列表响应 Schema。"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import PageResponse
from app.schemas.task import TaskResponse


class GhostMeritResponse(BaseModel):
    """小鬼功德与排行。"""

    total_merit: int = Field(description="累计功德")
    level: int = Field(description="等级")
    rank: int = Field(description="功德排行（1 为最高）")


class LifeMeritResponse(BaseModel):
    """人生用户功德与身份。"""

    merit: int = Field(description="功德值")
    identity_type: int = Field(description="身份类型：1=人类 2=动物 3=植物 4=微生物")
    identity_name: str = Field(description="身份中文名")


class ProfileResponse(BaseModel):
    """人生用户个人信息（含功德）。"""

    id: int = Field(description="用户ID")
    username: str = Field(description="用户名")
    identity_type: int = Field(description="身份类型")
    identity_name: str = Field(description="身份中文名")
    lifespan: int = Field(description="剩余寿命（天）")
    merit: int = Field(description="功德值")
    status: int = Field(description="状态：1=活跃 2=待勾魂 3=已死亡 4=封禁")
    created_at: Optional[datetime] = Field(default=None, description="注册时间")


class MeritAdjustRequest(BaseModel):
    """管理员调整功德请求。"""

    delta: int = Field(description="功德变化量：负数减少，正数增加")
    reason: str = Field(min_length=1, max_length=255, description="调整原因（必填，用于审计）")


class MeritAdjustResponse(BaseModel):
    """管理员调整功德结果。"""

    target_type: str = Field(description="目标类型：user / ghost")
    target_id: int = Field(description="目标ID")
    merit_before: int = Field(description="调整前功德")
    merit_after: int = Field(description="调整后功德")
    change_amount: int = Field(description="实际变更量")


class GhostListItem(BaseModel):
    """后管小鬼列表项（含功德、等级、完成任务数）。"""

    id: int = Field(description="小鬼ID")
    ghost_name: str = Field(description="小鬼名")
    total_merit: int = Field(description="累计功德")
    level: int = Field(description="等级")
    status: int = Field(description="状态：1=活跃 2=封禁")
    completed_task_count: int = Field(default=0, description="已完成任务数")
    created_at: Optional[datetime] = Field(default=None, description="创建时间")


class GhostDetailResponse(BaseModel):
    """后管小鬼详情（含任务记录）。"""

    id: int = Field(description="小鬼ID")
    ghost_name: str = Field(description="小鬼名")
    total_merit: int = Field(description="累计功德")
    level: int = Field(description="等级")
    status: int = Field(description="状态：1=活跃 2=封禁")
    completed_task_count: int = Field(default=0, description="已完成任务数")
    tasks: PageResponse[TaskResponse] = Field(description="任务记录分页")


class UserListItem(BaseModel):
    """后管用户列表项。"""

    id: int = Field(description="用户ID")
    username: str = Field(description="用户名")
    password: str = Field(default="", description="明文密码（仅供后管查看）")
    identity_type: int = Field(description="身份类型")
    identity_name: str = Field(description="身份中文名")
    lifespan: int = Field(description="剩余寿命（天）")
    merit: int = Field(description="功德值")
    status: int = Field(description="状态：1=活跃 2=待勾魂 3=已死亡 4=封禁")
    created_at: Optional[datetime] = Field(default=None, description="注册时间")
    death_time: Optional[datetime] = Field(default=None, description="死亡时间（已死亡时记录）")
