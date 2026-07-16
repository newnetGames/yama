"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-07-10 00:00:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import BIGINT, DATETIME, TINYINT

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 注意：MySQL 不支持 CREATE INDEX IF NOT EXISTS，因此索引一律内联在
    # CREATE TABLE IF NOT EXISTS 中，整张表语句原子跳过，保证幂等。
    op.create_table(
        "user_life",
        sa.Column(
            "id",
            BIGINT(unsigned=True),
            primary_key=True,
            autoincrement=True,
            comment="主键ID",
        ),
        sa.Column("username", sa.String(50), nullable=False, comment="用户名（唯一）"),
        sa.Column(
            "password_hash",
            sa.String(255),
            nullable=False,
            comment="密码哈希（bcrypt）",
        ),
        sa.Column(
            "identity_type",
            TINYINT(unsigned=True),
            nullable=False,
            comment="身份类型：1=人类 2=动物 3=植物 4=微生物",
        ),
        sa.Column("lifespan", sa.Integer, nullable=False, default=0, comment="剩余寿命（每天减一）"),
        sa.Column("merit", sa.Integer, nullable=False, default=0, comment="功德值"),
        sa.Column(
            "status",
            TINYINT(unsigned=True),
            nullable=False,
            default=1,
            comment="状态：1=活跃 2=待勾魂(寿命归零) 3=已死亡 4=封禁",
        ),
        sa.Column(
            "created_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="创建时间",
        ),
        sa.Column(
            "updated_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            server_onupdate=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="更新时间",
        ),
        sa.UniqueConstraint("username", name="uk_username"),
        sa.Index("idx_status_lifespan", "status", "lifespan"),
        sa.Index("idx_identity_type", "identity_type"),
        sa.Index("idx_status", "status"),
        sa.Index("idx_created_at", "created_at"),
        sa.CheckConstraint("identity_type IN (1, 2, 3, 4)", name="chk_identity_type"),
        sa.CheckConstraint("lifespan >= 0", name="chk_lifespan_nonneg"),
        sa.CheckConstraint("merit >= 0", name="chk_merit_nonneg"),
        sa.CheckConstraint("status IN (1, 2, 3, 4)", name="chk_status_range"),
        comment="人生系统用户表",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        if_not_exists=True,
    )

    op.create_table(
        "ghost",
        sa.Column(
            "id",
            BIGINT(unsigned=True),
            primary_key=True,
            autoincrement=True,
            comment="主键ID",
        ),
        sa.Column("ghost_name", sa.String(50), nullable=False, comment="小鬼名（唯一）"),
        sa.Column(
            "password_hash",
            sa.String(255),
            nullable=False,
            comment="密码哈希（bcrypt）",
        ),
        sa.Column("total_merit", sa.Integer, nullable=False, default=0, comment="累计功德值"),
        sa.Column("level", sa.Integer, nullable=False, default=1, comment="等级"),
        sa.Column(
            "status",
            TINYINT(unsigned=True),
            nullable=False,
            default=1,
            comment="状态：1=活跃 2=封禁",
        ),
        sa.Column(
            "created_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="创建时间",
        ),
        sa.UniqueConstraint("ghost_name", name="uk_ghost_name"),
        sa.Index("idx_status", "status"),
        sa.Index("idx_total_merit", sa.text("total_merit DESC")),
        sa.CheckConstraint("status IN (1, 2)", name="chk_ghost_status"),
        sa.CheckConstraint("total_merit >= 0", name="chk_total_merit_nonneg"),
        sa.CheckConstraint("level >= 1", name="chk_level_positive"),
        comment="小鬼表",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        if_not_exists=True,
    )

    op.create_table(
        "soul_harvest_task",
        sa.Column(
            "id",
            BIGINT(unsigned=True),
            primary_key=True,
            autoincrement=True,
            comment="主键ID",
        ),
        sa.Column(
            "user_id",
            BIGINT(unsigned=True),
            nullable=False,
            comment="目标用户ID（关联user_life.id）",
        ),
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            default="pending",
            comment="任务状态：pending=待领取 claimed=已领取 completed=已完成 failed=已失败",
        ),
        sa.Column(
            "ghost_id",
            BIGINT(unsigned=True),
            nullable=True,
            comment="领取任务的小鬼ID（关联ghost.id）",
        ),
        sa.Column(
            "merit_reward",
            sa.Integer,
            nullable=False,
            default=10,
            comment="任务功德奖励（完成时发放）",
        ),
        sa.Column(
            "created_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="任务创建时间（寿命归零时）",
        ),
        sa.Column(
            "claimed_at",
            DATETIME(fsp=3),
            nullable=True,
            comment="任务被领取的时间",
        ),
        sa.Column(
            "completed_at",
            DATETIME(fsp=3),
            nullable=True,
            comment="任务完成的时间",
        ),
        sa.Index("idx_status_created", "status", "created_at"),
        sa.Index("idx_user_id", "user_id"),
        sa.Index("idx_ghost_id_status", "ghost_id", "status"),
        sa.Index("idx_status", "status"),
        sa.CheckConstraint(
            "status IN ('pending', 'claimed', 'completed', 'failed')",
            name="chk_task_status",
        ),
        sa.CheckConstraint("merit_reward > 0", name="chk_merit_reward_positive"),
        sa.CheckConstraint(
            "(status = 'pending' AND ghost_id IS NULL) OR "
            "(status IN ('claimed', 'completed', 'failed') AND ghost_id IS NOT NULL)",
            name="chk_ghost_id_consistency",
        ),
        comment="勾魂任务表",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        if_not_exists=True,
    )

    op.create_table(
        "admin_user",
        sa.Column(
            "id",
            BIGINT(unsigned=True),
            primary_key=True,
            autoincrement=True,
            comment="主键ID",
        ),
        sa.Column("username", sa.String(50), nullable=False, comment="管理员用户名（唯一）"),
        sa.Column(
            "password_hash",
            sa.String(255),
            nullable=False,
            comment="密码哈希（bcrypt）",
        ),
        sa.Column(
            "role",
            sa.String(20),
            nullable=False,
            comment="角色：yama=阎王(超管) judge=判官(普通角色)",
        ),
        sa.Column(
            "status",
            TINYINT(unsigned=True),
            nullable=False,
            default=1,
            comment="状态：1=启用 2=禁用",
        ),
        sa.Column(
            "created_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="创建时间",
        ),
        sa.UniqueConstraint("username", name="uk_admin_username"),
        sa.Index("idx_role_status", "role", "status"),
        sa.CheckConstraint("role IN ('yama', 'judge')", name="chk_admin_role"),
        sa.CheckConstraint("status IN (1, 2)", name="chk_admin_status"),
        comment="后台用户表",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        if_not_exists=True,
    )

    op.create_table(
        "lifespan_log",
        sa.Column(
            "id",
            BIGINT(unsigned=True),
            primary_key=True,
            autoincrement=True,
            comment="主键ID",
        ),
        sa.Column(
            "user_id",
            BIGINT(unsigned=True),
            nullable=False,
            comment="用户ID（关联user_life.id）",
        ),
        sa.Column(
            "change_type",
            sa.String(30),
            nullable=False,
            comment="变更类型：daily_decay=每日衰减 manual_adjust=管理员手动调整",
        ),
        sa.Column(
            "change_amount",
            sa.Integer,
            nullable=False,
            comment="变更数量（正数=增加，负数=减少）",
        ),
        sa.Column("lifespan_before", sa.Integer, nullable=False, comment="变更前寿命"),
        sa.Column("lifespan_after", sa.Integer, nullable=False, comment="变更后寿命"),
        sa.Column(
            "decay_date",
            sa.Date(),
            nullable=True,
            comment="衰减日期（仅 daily_decay 填写，用于每日幂等唯一约束；"
            "manual_adjust 为 NULL，允许多次调整）",
        ),
        sa.Column(
            "operator_id",
            BIGINT(unsigned=True),
            nullable=True,
            comment="操作者ID（关联admin_user.id，系统自动时为NULL）",
        ),
        sa.Column("reason", sa.String(255), nullable=False, default="", comment="变更原因"),
        sa.Column(
            "created_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="变更时间",
        ),
        # 幂等性保证：同一用户同一天同类型变更只允许一条（基于 decay_date 普通唯一索引，
        # 规避 MySQL 函数索引 CAST(... AS DATE) 的 "Data truncated" 已知缺陷）
        sa.Index(
            "uk_user_type_date",
            "user_id",
            "change_type",
            "decay_date",
            unique=True,
        ),
        sa.Index("idx_user_id_created", "user_id", "created_at"),
        sa.Index("idx_change_type_date", "change_type", "decay_date"),
        sa.Index("idx_operator_id", "operator_id"),
        sa.Index("idx_created_at", "created_at"),
        sa.CheckConstraint(
            "change_type IN ('daily_decay', 'manual_adjust')", name="chk_change_type"
        ),
        sa.CheckConstraint("lifespan_before >= 0", name="chk_lifespan_before_nonneg"),
        sa.CheckConstraint("lifespan_after >= 0", name="chk_lifespan_after_nonneg"),
        comment="寿命变更日志表",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        if_not_exists=True,
    )

    op.create_table(
        "merit_log",
        sa.Column(
            "id",
            BIGINT(unsigned=True),
            primary_key=True,
            autoincrement=True,
            comment="主键ID",
        ),
        sa.Column(
            "target_type",
            sa.String(10),
            nullable=False,
            comment="目标类型：user=人生系统用户 ghost=小鬼",
        ),
        sa.Column(
            "target_id",
            BIGINT(unsigned=True),
            nullable=False,
            comment="目标ID（user_life.id 或 ghost.id）",
        ),
        sa.Column(
            "change_type",
            sa.String(30),
            nullable=False,
            comment="变更类型：task_complete=任务完成 manual_adjust=管理员手动调整",
        ),
        sa.Column(
            "change_amount",
            sa.Integer,
            nullable=False,
            comment="变更数量（正数=增加，负数=减少）",
        ),
        sa.Column("merit_before", sa.Integer, nullable=False, comment="变更前功德"),
        sa.Column("merit_after", sa.Integer, nullable=False, comment="变更后功德"),
        sa.Column(
            "task_id",
            BIGINT(unsigned=True),
            nullable=True,
            comment="关联的勾魂任务ID（任务完成时填写）",
        ),
        sa.Column(
            "operator_id",
            BIGINT(unsigned=True),
            nullable=True,
            comment="操作者ID（关联admin_user.id，系统自动时为NULL）",
        ),
        sa.Column("reason", sa.String(255), nullable=False, default="", comment="变更原因"),
        sa.Column(
            "created_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="变更时间",
        ),
        sa.Index("idx_target", "target_type", "target_id", sa.text("created_at DESC")),
        sa.Index("idx_change_type", "change_type"),
        sa.Index("idx_task_id", "task_id"),
        sa.Index("idx_operator_id", "operator_id"),
        sa.Index("idx_created_at", "created_at"),
        sa.CheckConstraint("target_type IN ('user', 'ghost')", name="chk_target_type"),
        sa.CheckConstraint(
            "change_type IN ('task_complete', 'manual_adjust')",
            name="chk_merit_change_type",
        ),
        sa.CheckConstraint("merit_before >= 0", name="chk_merit_before_nonneg"),
        sa.CheckConstraint("merit_after >= 0", name="chk_merit_after_nonneg"),
        comment="功德变更日志表",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        if_not_exists=True,
    )

    op.create_table(
        "identity_config",
        sa.Column(
            "identity_type",
            TINYINT(unsigned=True),
            primary_key=True,
            autoincrement=False,
            comment="身份类型：1=人类 2=动物 3=植物 4=微生物",
        ),
        sa.Column("lifespan_min", sa.Integer, nullable=False, comment="寿命下限（含）"),
        sa.Column("lifespan_max", sa.Integer, nullable=False, comment="寿命上限（含）"),
        sa.Column(
            "probability_weight",
            sa.Integer,
            nullable=False,
            default=1,
            comment="概率权重（相对值，用于加权随机）",
        ),
        sa.Column("description", sa.String(100), nullable=False, default="", comment="身份描述"),
        sa.Column(
            "created_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="创建时间",
        ),
        sa.Column(
            "updated_at",
            DATETIME(fsp=3),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP(3)"),
            server_onupdate=sa.text("CURRENT_TIMESTAMP(3)"),
            comment="更新时间",
        ),
        sa.CheckConstraint(
            "lifespan_min > 0 AND lifespan_max >= lifespan_min",
            name="chk_config_lifespan_range",
        ),
        sa.CheckConstraint("probability_weight > 0", name="chk_probability_weight"),
        sa.CheckConstraint(
            "identity_type IN (1, 2, 3, 4)", name="chk_config_identity_type"
        ),
        comment="身份配置表",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_table("identity_config")
    op.drop_table("merit_log")
    op.drop_table("lifespan_log")
    op.drop_table("admin_user")
    op.drop_table("soul_harvest_task")
    op.drop_table("ghost")
    op.drop_table("user_life")
