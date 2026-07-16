"""身份随机生成服务。

依据 identity_config 表的概率权重做加权随机，生成身份类型与寿命：
- 身份类型：random.choices(weights=probability_weight)
- 寿命：random.randint(lifespan_min, lifespan_max)
配置可经后管动态调整，无需改代码（见 ADR-003）。
"""

import random

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BizError
from app.models.identity_config import IdentityConfig

# 身份类型 -> 中文名（兜底用；正式映射以 identity_config 表为准，见 get_identity_name_map）
IDENTITY_NAMES: dict[int, str] = {
    1: "人类",
    2: "动物",
    3: "植物",
    4: "微生物",
}


async def get_identity_name_map(db: AsyncSession) -> dict[int, str]:
    """从 identity_config 表构建 身份类型 -> 显示名 映射（数据库枚举为唯一来源）。

    identity_config.description 形如 "人类 — 标准寿命..."，取 "—" 前的中文名作为显示名；
    若表为空或记录缺描述，则回退到 IDENTITY_NAMES 兜底，保证不出现裸类型码。
    """
    result = await db.execute(
        select(IdentityConfig.identity_type, IdentityConfig.description).order_by(
            IdentityConfig.identity_type
        )
    )
    mapping: dict[int, str] = {}
    for identity_type, description in result.all():
        name = ""
        if description:
            # 取 "—" 或 "-" 前的中文名（兼容全角/半角分隔符）
            name = description.split("—")[0].split("-")[0].strip()
        if not name:
            name = IDENTITY_NAMES.get(identity_type, f"身份({identity_type})")
        mapping[identity_type] = name
    return mapping


async def generate_identity(db: AsyncSession) -> tuple[int, int, str]:
    """随机生成身份类型、寿命与身份名。

    返回 (identity_type, lifespan, identity_name)。
    身份配置表为空时抛 BizError(50001)。
    """
    result = await db.execute(
        select(IdentityConfig).order_by(IdentityConfig.identity_type)
    )
    configs = list(result.scalars().all())
    if not configs:
        raise BizError(50001, "身份配置表为空，请联系管理员")

    # 按 probability_weight 加权随机选择身份类型
    types = [c.identity_type for c in configs]
    weights = [c.probability_weight for c in configs]
    chosen_type = random.choices(types, weights=weights, k=1)[0]

    # 在选中身份的寿命范围内均匀随机
    chosen_config = next(c for c in configs if c.identity_type == chosen_type)
    lifespan = random.randint(chosen_config.lifespan_min, chosen_config.lifespan_max)

    # 显示名以 identity_config.description 为准（取 "—" 前的中文名）
    raw = chosen_config.description or ""
    identity_name = (
        raw.split("—")[0].split("-")[0].strip()
        or IDENTITY_NAMES.get(chosen_type, f"未知身份({chosen_type})")
    )
    return chosen_type, lifespan, identity_name
