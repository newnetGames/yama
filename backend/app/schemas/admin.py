"""后管数据看板响应 Schema。"""

from pydantic import BaseModel, Field


class IdentityDistributionItem(BaseModel):
    """身份类型分布项。"""

    identity_type: int = Field(description="身份类型：1=人类 2=动物 3=植物 4=微生物")
    identity_name: str = Field(description="身份中文名")
    count: int = Field(description="该身份用户数")


class DailyRegistrationItem(BaseModel):
    """每日注册趋势项。"""

    date: str = Field(description="日期 YYYY-MM-DD")
    count: int = Field(description="当日注册用户数")


class DashboardStatsResponse(BaseModel):
    """后管数据看板统计。"""

    total_users: int = Field(description="总用户数")
    active_users: int = Field(description="活跃用户数（status=1）")
    pending_tasks: int = Field(description="待领取任务数（status=pending）")
    ghost_count: int = Field(description="小鬼总数")
    identity_distribution: list[IdentityDistributionItem] = Field(
        description="身份类型分布"
    )
    daily_registrations: list[DailyRegistrationItem] = Field(
        description="每日注册趋势（近 14 天）"
    )
