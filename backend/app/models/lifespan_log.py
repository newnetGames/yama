"""寿命变更日志表 (lifespan_log)。"""

from datetime import date

from sqlalchemy import CheckConstraint, Date, Index, Integer, String
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin


class LifespanLog(Base, CreatedAtMixin):
    __tablename__ = "lifespan_log"

    __table_args__ = (
        # 幂等性保证：同一用户同一天同类型变更只允许一条（基于 decay_date 普通唯一索引，
        # 规避 MySQL 函数索引 CAST(... AS DATE) 的 "Data truncated" 已知缺陷）
        Index(
            "uk_user_type_date",
            "user_id",
            "change_type",
            "decay_date",
            unique=True,
        ),
        Index("idx_user_id_created", "user_id", "created_at"),
        Index("idx_change_type_date", "change_type", "decay_date"),
        Index("idx_operator_id", "operator_id"),
        Index("idx_created_at", "created_at"),
        CheckConstraint(
            "change_type IN ('daily_decay', 'manual_adjust')", name="chk_change_type"
        ),
        CheckConstraint("lifespan_before >= 0", name="chk_lifespan_before_nonneg"),
        CheckConstraint("lifespan_after >= 0", name="chk_lifespan_after_nonneg"),
        {"comment": "寿命变更日志表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键ID"
    )
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        nullable=False,
        comment="用户ID（关联user_life.id）",
    )
    change_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        comment="变更类型：daily_decay=每日衰减 manual_adjust=管理员手动调整",
    )
    change_amount: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="变更数量（正数=增加，负数=减少）"
    )
    lifespan_before: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="变更前寿命"
    )
    lifespan_after: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="变更后寿命"
    )
    decay_date: Mapped[date | None] = mapped_column(
        Date,
        nullable=True,
        comment="衰减日期（仅 daily_decay 填写，用于每日幂等唯一约束；"
        "manual_adjust 为 NULL，允许多次调整）",
    )
    operator_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        nullable=True,
        comment="操作者ID（关联admin_user.id，系统自动时为NULL）",
    )
    reason: Mapped[str] = mapped_column(
        String(255), nullable=False, default="", comment="变更原因"
    )
