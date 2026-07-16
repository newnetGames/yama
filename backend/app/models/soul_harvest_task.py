"""勾魂任务表 (soul_harvest_task)。"""

from datetime import datetime

from sqlalchemy import CheckConstraint, Index, Integer, String
from sqlalchemy.dialects.mysql import BIGINT, DATETIME
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin


class SoulHarvestTask(Base, CreatedAtMixin):
    __tablename__ = "soul_harvest_task"

    __table_args__ = (
        Index("idx_status_created", "status", "created_at"),
        Index("idx_user_id", "user_id"),
        Index("idx_ghost_id_status", "ghost_id", "status"),
        Index("idx_status", "status"),
        CheckConstraint(
            "status IN ('pending', 'claimed', 'completed', 'failed')",
            name="chk_task_status",
        ),
        CheckConstraint("merit_reward > 0", name="chk_merit_reward_positive"),
        CheckConstraint(
            "(status = 'pending' AND ghost_id IS NULL) OR "
            "(status IN ('claimed', 'completed', 'failed') AND ghost_id IS NOT NULL)",
            name="chk_ghost_id_consistency",
        ),
        {"comment": "勾魂任务表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键ID"
    )
    user_id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True),
        nullable=False,
        comment="目标用户ID（关联user_life.id）",
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="pending",
        comment="任务状态：pending=待领取 claimed=已领取 completed=已完成 failed=已失败",
    )
    ghost_id: Mapped[int | None] = mapped_column(
        BIGINT(unsigned=True),
        nullable=True,
        comment="领取任务的小鬼ID（关联ghost.id）",
    )
    merit_reward: Mapped[int] = mapped_column(
        Integer, nullable=False, default=10, comment="任务功德奖励（完成时发放）"
    )
    claimed_at: Mapped[datetime | None] = mapped_column(
        DATETIME(fsp=3), nullable=True, comment="任务被领取的时间"
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DATETIME(fsp=3), nullable=True, comment="任务完成的时间"
    )
