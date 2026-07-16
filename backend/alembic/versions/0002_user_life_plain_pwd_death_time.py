"""add password_plain and death_time to user_life

Revision ID: 0002_user_life_extra
Revises: 0001_initial
Create Date: 2026-07-13 00:00:00
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.mysql import DATETIME

revision: str = "0002_user_life_extra"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_life",
        sa.Column(
            "password_plain",
            sa.String(255),
            nullable=False,
            server_default=sa.text("''"),
            comment="明文密码（仅供后管查看，存在泄露风险，生产建议改为可逆加密）",
        ),
    )
    op.add_column(
        "user_life",
        sa.Column(
            "death_time",
            DATETIME(fsp=3),
            nullable=True,
            comment="死亡时间（status=3 已死亡时记录）",
        ),
    )


def downgrade() -> None:
    op.drop_column("user_life", "death_time")
    op.drop_column("user_life", "password_plain")
