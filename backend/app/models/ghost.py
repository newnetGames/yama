"""小鬼表 (ghost)。"""

from sqlalchemy import CheckConstraint, Index, Integer, String, UniqueConstraint, text
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin


class Ghost(Base, CreatedAtMixin):
    __tablename__ = "ghost"

    __table_args__ = (
        UniqueConstraint("ghost_name", name="uk_ghost_name"),
        Index("idx_status", "status"),
        Index("idx_total_merit", text("total_merit DESC")),
        CheckConstraint("status IN (1, 2)", name="chk_ghost_status"),
        CheckConstraint("total_merit >= 0", name="chk_total_merit_nonneg"),
        CheckConstraint("level >= 1", name="chk_level_positive"),
        {"comment": "小鬼表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键ID"
    )
    ghost_name: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="小鬼名（唯一）"
    )
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="密码哈希（bcrypt）"
    )
    total_merit: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, comment="累计功德值"
    )
    level: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, comment="等级"
    )
    status: Mapped[int] = mapped_column(
        TINYINT(unsigned=True),
        nullable=False,
        default=1,
        comment="状态：1=活跃 2=封禁",
    )
