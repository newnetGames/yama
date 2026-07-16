"""人生系统用户表 (user_life)。"""

from datetime import datetime

from sqlalchemy import CheckConstraint, Index, Integer, String, UniqueConstraint
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class UserLife(Base, TimestampMixin):
    __tablename__ = "user_life"

    __table_args__ = (
        UniqueConstraint("username", name="uk_username"),
        Index("idx_status_lifespan", "status", "lifespan"),
        Index("idx_identity_type", "identity_type"),
        Index("idx_status", "status"),
        Index("idx_created_at", "created_at"),
        CheckConstraint("identity_type IN (1, 2, 3, 4)", name="chk_identity_type"),
        CheckConstraint("lifespan >= 0", name="chk_lifespan_nonneg"),
        CheckConstraint("merit >= 0", name="chk_merit_nonneg"),
        CheckConstraint("status IN (1, 2, 3, 4)", name="chk_status_range"),
        {"comment": "人生系统用户表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True,
        comment="主键ID",
    )
    username: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="用户名（唯一）"
    )
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="密码哈希（bcrypt）"
    )
    identity_type: Mapped[int] = mapped_column(
        TINYINT(unsigned=True),
        nullable=False,
        comment="身份类型：1=人类 2=动物 3=植物 4=微生物",
    )
    lifespan: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="剩余寿命（每天减一）"
    )
    merit: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="功德值"
    )
    status: Mapped[int] = mapped_column(
        TINYINT(unsigned=True),
        nullable=False,
        default=1,
        comment="状态：1=活跃 2=待勾魂(寿命归零) 3=已死亡 4=封禁",
    )
    password_plain: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="",
        comment="明文密码（仅供后管查看，存在泄露风险，生产建议改为可逆加密）",
    )
    death_time: Mapped[datetime | None] = mapped_column(
        DATETIME(fsp=3),
        nullable=True,
        comment="死亡时间（status=3 已死亡时记录）",
    )
