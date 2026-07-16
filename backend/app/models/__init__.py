"""ORM 模型聚合导入，供 Alembic env.py 与业务层统一引用。"""

from app.models.base import Base
from app.models.admin_user import AdminUser
from app.models.ghost import Ghost
from app.models.identity_config import IdentityConfig
from app.models.lifespan_log import LifespanLog
from app.models.merit_log import MeritLog
from app.models.soul_harvest_task import SoulHarvestTask
from app.models.user_life import UserLife

__all__ = [
    "Base",
    "AdminUser",
    "Ghost",
    "IdentityConfig",
    "LifespanLog",
    "MeritLog",
    "SoulHarvestTask",
    "UserLife",
]
