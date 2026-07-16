"""功德变更日志表 (merit_log)。"""

from sqlalchemy import CheckConstraint, Index, Integer, String, text
from sqlalchemy.dialects.mysql import BIGINT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin


class MeritLog(Base, CreatedAtMixin):
    __tablename__ = "merit_log"

    __table_args__ = (
        Index("idx_target", "target_type", "target_id", text("created_at DESC")),
        Index("idx_change_type", "change_type"),
        Index("idx_task_id", "task_id"),
        Index("idx_operator_id", "operator_id"),
        Index("idx_created_at", "created_at"),
        CheckConstraint("target_type IN ('user', 'ghost')", name="chk_target_type"),
        CheckConstraint(
            "change_type IN ('task_complete', 'manual_adjust')",
            name="chk_merit_change_type",
        ),
        CheckConstraint("merit_before >= 0", name="chk_merit_before_nonneg"),
        CheckConstraint("merit_after >= 0", name="chk_merit_after_nonneg"),
        {"comment": "功德变更日志表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键ID"
    )
    target_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
        comment="目标类型：user=人生系统用户 ghost=小鬼",
    )
    target_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        nullable=False,
        comment="目标ID（user_life.id 或 ghost.id）",
    )
    change_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        comment="变更类型：task_complete=任务完成 manual_adjust=管理员手动调整",
    )
    change_amount: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="变更数量（正数=增加，负数=减少）"
    )
    merit_before: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="变更前功德"
    )
    merit_after: Mapped[int] = mapped_column(
        Integer, nullable=False, comment="变更后功德"
    )
    task_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        nullable=True,
        comment="关联的勾魂任务ID（任务完成时填写）",
    )
    operator_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        nullable=True,
        comment="操作者ID（关联admin_user.id，系统自动时为NULL）",
    )
    reason: Mapped[str] = mapped_column(
        String(255), nullable=False, default="", comment="变更原因"
    )
