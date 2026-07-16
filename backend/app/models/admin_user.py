"""后台用户表 (admin_user)。"""

from sqlalchemy import CheckConstraint, Index, String, UniqueConstraint
from sqlalchemy.dialects.mysql import BIGINT, TINYINT
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, CreatedAtMixin


class AdminUser(Base, CreatedAtMixin):
    __tablename__ = "admin_user"

    __table_args__ = (
        UniqueConstraint("username", name="uk_admin_username"),
        Index("idx_role_status", "role", "status"),
        CheckConstraint("role IN ('yama', 'judge')", name="chk_admin_role"),
        CheckConstraint("status IN (1, 2)", name="chk_admin_status"),
        {"comment": "后台用户表"},
    )

    id: Mapped[int] = mapped_column(
        BIGINT(unsigned=True), primary_key=True, autoincrement=True, comment="主键ID"
    )
    username: Mapped[str] = mapped_column(
        String(50), nullable=False, comment="管理员用户名（唯一）"
    )
    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False, comment="密码哈希（bcrypt）"
    )
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="角色：yama=阎王(超管) judge=判官(普通角色)",
    )
    status: Mapped[int] = mapped_column(
        TINYINT(unsigned=True),
        nullable=False,
        default=1,
        comment="状态：1=启用 2=禁用",
    )
