from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import CreatedAt, choice


class Role(StrEnum):
    STUDENT = "student"
    SUPERVISOR = "supervisor"
    COORDINATOR = "coordinator"


class User(CreatedAt, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)  # always stored in lower case
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[Role] = mapped_column(choice(Role, "role"))
    is_active: Mapped[bool] = mapped_column(default=True)

    student: Mapped["StudentProfile | None"] = relationship(back_populates="user")
    supervisor: Mapped["SupervisorProfile | None"] = relationship(back_populates="user")


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    student_no: Mapped[str] = mapped_column(String(20), unique=True)
    program: Mapped[str] = mapped_column(String(60))

    user: Mapped[User] = relationship(back_populates="student")


class SupervisorProfile(Base):
    __tablename__ = "supervisor_profiles"
    __table_args__ = (CheckConstraint("max_groups BETWEEN 0 AND 20", name="max_groups_range"),)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    department: Mapped[str] = mapped_column(String(100))
    max_groups: Mapped[int]

    user: Mapped[User] = relationship(back_populates="supervisor")


class RefreshToken(Base):
    """Only the hash is stored, so a leaked database does not leak usable tokens."""

    __tablename__ = "refresh_tokens"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
