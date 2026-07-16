"""身份配置表 (identity_config)。"""

from sqlalchemy import CheckConstraint, Integer, String
from sqlalchemy.dialects.mysql import TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class IdentityConfig(Base, TimestampMixin):
    __tablename__ = "identity_config"

    __table_args__ = (
        CheckConstraint(
            "lifespan_min > 0 AND lifespan_max >= lifespan_min",
            name="chk_config_lifespan_range",
        ),
        CheckConstraint("probability_weight > 0", name="chk_probability_weight"),
        CheckConstraint("identity_type IN (1, 2, 3, 4)", name="chk_config_identity_type"),
        {"comment": "身份配置表"},
    )

    identity_type: Mapped[int] = mapped_column(
        TINYINT(unsigned=True),
        primary_key=True,
        autoincrement=False,
        comment="身份类型：1=人类 2=动物 3=植物 4=微生物",
    )
    lifespan_min: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="寿命下限（含）"
    )
    lifespan_max: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="寿命上限（含）"
    )
    probability_weight: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, comment="概率权重（相对值，用于加权随机）"
    )
    description: Mapped[str] = mapped_column(
        String(100), nullable=False, default="", comment="身份描述"
    )
