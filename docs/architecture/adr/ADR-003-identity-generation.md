# ADR-003: 身份随机生成策略

> **状态**: 已决定  
> **日期**: 2026-07-10  
> **决策者**: 程基岩（engineering-lead）

---

## 上下文

人生系统用户注册时，系统需随机生成一个身份（人类/动物/植物/微生物）和对应的寿命。这是游戏的核心体验之一——"投胎随机性"。

### 业务规则

| 身份类型 | 编号 | 寿命范围 | 说明 |
|---------|------|---------|------|
| 人类 | 1 | 1-100 | 标准寿命，中等概率 |
| 动物 | 2 | 1-10000 | 长寿命可能，低概率 |
| 植物 | 3 | 1-100000 | 极长寿命，极低概率 |
| 微生物 | 4 | 1-10 | 极短寿命，较高概率 |

### 技术需求

1. **概率分布**：不同身份类型应有不同的出现概率，增加游戏趣味性
2. **寿命随机**：在身份类型确定的寿命范围内随机生成
3. **并发安全**：高并发注册时不能出现用户名冲突
4. **可配置**：概率权重和寿命范围应可动态调整（无需改代码）

### 候选方案

| 方案 | 策略 | 核心特征 |
|------|------|---------|
| A | 加权随机 + UUID 用户名 | Python `random.choices` 加权随机，用户名自动生成 UUID |
| B | 加权随机 + 自增序列用户名 | 加权随机 + 数据库序列生成可读用户名 |
| C | 纯均匀随机 | 四种身份等概率出现 |

---

## 决策

**选择方案 A：加权随机选择 + 数据库配置驱动 + UUID 用户名**

- **身份类型**：使用 `random.choices()` 加权随机选择，权重从 `identity_config` 表读取
- **寿命**：在身份类型的 `[lifespan_min, lifespan_max]` 范围内均匀随机
- **用户名唯一性**：用户自选用户名 + 数据库唯一约束 + 并发重试机制

---

## 理由

### 1. 加权随机 — 增加游戏趣味性

如果四种身份等概率出现（各 25%），游戏的"投胎"体验会很平淡。加权随机可以让常见身份（人类、微生物）出现频率高，稀有身份（植物、动物）出现频率低，增加惊喜感。

**默认概率权重设计**：

| 身份类型 | 概率权重 | 出现概率 | 设计理由 |
|---------|---------|---------|---------|
| 微生物 | 40 | 40% | 寿命极短（1-10），快速体验生死循环，高频出现让玩家快速进入"勾魂"环节 |
| 人类 | 35 | 35% | 标准体验，寿命适中（1-100），作为游戏基准线 |
| 动物 | 15 | 15% | 寿命范围大（1-10000），可能出现"千年龟"之类的惊喜，中等稀有 |
| 植物 | 10 | 10% | 寿命极长（1-100000），可能出现"万年古树"，极稀有，作为彩蛋 |

```python
import random
from app.models import IdentityConfig

async def generate_identity(db: AsyncSession) -> tuple[int, int]:
    """
    随机生成身份类型和寿命。
    返回 (identity_type, lifespan)
    """
    # 从数据库读取身份配置（可动态调整）
    configs = await db.execute(
        select(IdentityConfig).order_by(IdentityConfig.identity_type)
    )
    configs = configs.scalars().all()

    if not configs:
        raise BizError(50001, "身份配置表为空，请联系管理员")

    # 加权随机选择身份类型
    types = [c.identity_type for c in configs]
    weights = [c.probability_weight for c in configs]
    chosen_type = random.choices(types, weights=weights, k=1)[0]

    # 获取选中身份的配置
    chosen_config = next(c for c in configs if c.identity_type == chosen_type)

    # 在寿命范围内均匀随机
    lifespan = random.randint(chosen_config.lifespan_min, chosen_config.lifespan_max)

    return chosen_type, lifespan
```

### 2. 数据库配置驱动 — 可动态调整

身份类型的概率权重和寿命范围存储在 `identity_config` 表中，管理员可通过后管系统调整，无需修改代码或重启服务。

```sql
-- identity_config 表初始数据
INSERT INTO identity_config (identity_type, lifespan_min, lifespan_max, probability_weight, description) VALUES
(1, 1, 100,    35, '人类 — 标准寿命'),
(2, 1, 10000,  15, '动物 — 长寿可能'),
(3, 1, 100000, 10, '植物 — 极长寿命'),
(4, 1, 10,     40, '微生物 — 极短寿命');
```

**缓存优化**：身份配置数据变更频率极低，可缓存到 Redis（TTL 300s），减少数据库查询。管理员修改配置后主动清除缓存。

```python
async def get_identity_configs(db: AsyncSession) -> list[IdentityConfig]:
    """获取身份配置（带 Redis 缓存）"""
    cache_key = "identity:configs"
    cached = await redis.get(cache_key)
    if cached:
        return [IdentityConfig(**c) for c in json.loads(cached)]

    configs = await db.execute(select(IdentityConfig).order_by(IdentityConfig.identity_type))
    configs = configs.scalars().all()

    await redis.setex(cache_key, 300, json.dumps([c.to_dict() for c in configs]))
    return configs
```

### 3. 并发注册的唯一性保证

用户注册时需提供用户名，系统保证用户名唯一。并发注册场景下，可能出现两个请求同时使用了相同的用户名。

**方案：数据库唯一约束 + 捕获冲突 + 友好提示**

```python
async def register(db: AsyncSession, username: str, password: str) -> UserLife:
    """用户注册"""
    # 1. 随机生成身份和寿命
    identity_type, lifespan = await generate_identity(db)

    # 2. 创建用户
    user = UserLife(
        username=username,
        password_hash=hash_password(password),
        identity_type=identity_type,
        lifespan=lifespan,
        merit=0,
        status="active"
    )
    db.add(user)

    try:
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        # MySQL 唯一键冲突（errno=1062）
        if "1062" in str(e.orig):
            raise BizError(40902, "用户名已被占用")
        raise BizError(50001, "注册失败，请稍后重试")

    return user
```

**为什么不使用"先查再插"**：在并发场景下，"先 SELECT 检查用户名是否存在，再 INSERT"存在 TOCTOU（Time of Check to Time of Use）竞态条件——两个请求可能同时通过 SELECT 检查，然后都尝试 INSERT。数据库唯一约束是最可靠的防线，配合异常捕获提供友好提示。

**为什么不用 UUID 作用户名**：UUID 作为用户名虽然能保证唯一性，但用户体验差（无法记忆、无法自定义）。更好的方案是让用户自选用户名，用唯一约束保证唯一性。这更符合"注册"的用户预期。

### 4. 寿命随机算法选择

在 `[lifespan_min, lifespan_max]` 范围内使用均匀随机（`random.randint(min, max)`）。

**为什么不用正态分布或其他分布**：
- MVP 阶段不需要复杂的概率分布设计
- 均匀随机最透明、最易理解和调试
- 未来如果需要"大多数人类寿命在 60-80 之间"的效果，可以升级为截断正态分布，只需修改 `generate_identity` 函数，不影响接口和其他逻辑
- 身份配置表的 `lifespan_min` / `lifespan_max` 已经提供了范围控制，均匀分布在范围内即可

**随机数质量**：Python 的 `random` 模块使用 Mersenne Twister 算法，对于游戏场景的随机性足够。如果未来需要加密级随机（如涉及真实经济系统），可替换为 `secrets` 模块。

---

## 后果

### 正面后果

1. **游戏趣味性**：加权随机让投胎体验有惊喜感，稀有身份增加话题性
2. **可配置**：管理员可动态调整概率和寿命范围，支持运营活动（如"植物周"提高植物概率）
3. **并发安全**：数据库唯一约束保证用户名唯一，无竞态条件
4. **简单可靠**：均匀随机 + 加权选择的实现简单，易于测试和维护

### 负面后果

1. **概率可能不够精确**：`random.choices` 是伪随机，小样本下概率可能偏离权重。但对于游戏场景，这种偏差可接受。
2. **无防刷机制**：用户可无限注册账号获取高寿命身份。缓解：MVP 阶段不限注册；未来可加 IP 限制、验证码、注册频率限制。
3. **极端值可能影响平衡**：植物寿命可能随机到 100000，导致用户长期不参与勾魂环节。缓解：这是设计选择（长寿 = 不易死 = 少参与勾魂），需与设计团队确认是否需要寿命上限封顶。

### 待与设计团队确认

1. **概率权重是否合理**：当前微生物 40%、人类 35%、动物 15%、植物 10% 是否符合设计预期？
2. **寿命分布是否需要调整**：是否需要在范围内使用非均匀分布（如人类寿命偏向 60-80）？
3. **是否需要"大数法则"保底**：如连续 5 次投胎都是微生物，第 6 次是否提高人类概率？
4. **是否需要注册限制**：是否限制每个 IP/设备的注册次数？

---

## 备选方案评估

### 方案 B：加权随机 + 自增序列用户名

**思路**：用户名由系统自动生成（如 `user_00001`、`user_00002`），使用数据库自增序列保证唯一性。

**优势**：完全避免用户名冲突，注册流程更简单。

**劣势**：
- 用户体验差，无法自定义用户名
- 用户名无意义，难以记忆
- 不符合"注册"的常规用户预期

**结论**：除非设计团队明确要求"无需用户名、一键投胎"的体验，否则不采用。

### 方案 C：纯均匀随机

**思路**：四种身份等概率（各 25%）随机出现。

**优势**：实现最简单。

**劣势**：
- 缺乏游戏趣味性，没有"稀有身份"的惊喜感
- 微生物寿命极短（1-10），如果 25% 的用户都是微生物且寿命只有 1-2 天，体验会很差

**结论**：不适合游戏场景，加权随机是必要的。

---

## 实现伪代码

```python
# app/services/identity_service.py

import random
import json
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import UserLife, IdentityConfig, LifespanLog
from app.core.security import hash_password
from app.core.exceptions import BizError
from app.core.redis import redis_client


async def get_identity_configs(db: AsyncSession) -> list[IdentityConfig]:
    """获取身份配置（带 Redis 缓存，TTL=300s）"""
    cache_key = "identity:configs"
    cached = await redis_client.get(cache_key)
    if cached:
        return [IdentityConfig(**c) for c in json.loads(cached)]

    result = await db.execute(
        select(IdentityConfig).order_by(IdentityConfig.identity_type)
    )
    configs = result.scalars().all()
    if not configs:
        raise BizError(50001, "身份配置表为空")

    await redis_client.setex(
        cache_key, 300,
        json.dumps([{
            "identity_type": c.identity_type,
            "lifespan_min": c.lifespan_min,
            "lifespan_max": c.lifespan_max,
            "probability_weight": c.probability_weight,
            "description": c.description,
        } for c in configs])
    )
    return configs


async def generate_identity(db: AsyncSession) -> tuple[int, int]:
    """
    随机生成身份类型和寿命。
    返回 (identity_type, lifespan)
    """
    configs = await get_identity_configs(db)

    types = [c.identity_type for c in configs]
    weights = [c.probability_weight for c in configs]
    chosen_type = random.choices(types, weights=weights, k=1)[0]

    chosen_config = next(c for c in configs if c.identity_type == chosen_type)
    lifespan = random.randint(chosen_config.lifespan_min, chosen_config.lifespan_max)

    return chosen_type, lifespan


async def register_user(
    db: AsyncSession,
    username: str,
    password: str
) -> UserLife:
    """
    用户注册：随机生成身份 + 创建用户记录。
    并发安全：依赖数据库唯一约束处理用户名冲突。
    """
    # 参数校验
    if not (3 <= len(username) <= 20):
        raise BizError(40001, "用户名长度需在 3-20 之间")
    if not (6 <= len(password) <= 64):
        raise BizError(40001, "密码长度需在 6-64 之间")

    # 随机生成身份和寿命
    identity_type, lifespan = await generate_identity(db)

    # 创建用户
    user = UserLife(
        username=username,
        password_hash=hash_password(password),
        identity_type=identity_type,
        lifespan=lifespan,
        merit=0,
        status="active",
    )
    db.add(user)

    try:
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        if "1062" in str(e.orig):  # MySQL Duplicate Entry
            raise BizError(40902, "用户名已被占用")
        raise BizError(50001, "注册失败，请稍后重试")

    # 刷新获取自增 ID
    await db.refresh(user)
    return user
```

---

## 测试策略

| 测试场景 | 测试要点 | 验证方法 |
|---------|---------|---------|
| 概率分布 | 大样本下各身份出现频率接近权重 | 生成 10000 次，验证各类型频率偏差 < 5% |
| 寿命范围 | 寿命始终在 `[min, max]` 范围内 | 生成 1000 次，验证 min/max 边界 |
| 用户名冲突 | 并发注册相同用户名只有一个成功 | 模拟 10 个并发请求注册同一用户名 |
| 配置缓存 | 修改配置后缓存能正确失效 | 修改 identity_config → 清除缓存 → 验证新配置生效 |
| 空配置 | identity_config 表为空时抛出明确错误 | 清空表后调用 generate_identity，验证 BizError |

---

## 相关文档

- [技术架构文档](../01-tech-architecture.md)
- [数据库设计](../02-database-design.md) — identity_config 表 DDL
- [API 设计](../03-api-design.md) — POST /api/life/register 接口定义