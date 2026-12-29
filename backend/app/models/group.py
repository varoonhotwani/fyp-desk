from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import CreatedAt, choice
from app.models.user import StudentProfile, SupervisorProfile


class MemberStatus(StrEnum):
    INVITED = "invited"
    ACCEPTED = "accepted"


class RequestStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


class ProjectGroup(CreatedAt, Base):
    __tablename__ = "project_groups"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80), unique=True)

    members: Mapped[list["GroupMember"]] = relationship(back_populates="group", order_by="GroupMember.id")
    requests: Mapped[list["SupervisionRequest"]] = relationship(
        back_populates="group", order_by="SupervisionRequest.id"
    )


class GroupMember(Base):
    __tablename__ = "group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "student_id"),
        # A student can be invited by several groups, but can only belong to one.
        Index(
            "uq_group_members_one_group_per_student",
            "student_id",
            unique=True,
            postgresql_where=text("status = 'accepted'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("project_groups.id", ondelete="CASCADE"))
    student_id: Mapped[int] = mapped_column(ForeignKey("student_profiles.user_id"))
    is_leader: Mapped[bool] = mapped_column(default=False)
    status: Mapped[MemberStatus] = mapped_column(choice(MemberStatus, "status"))
    joined_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    group: Mapped[ProjectGroup] = relationship(back_populates="members")
    student: Mapped[StudentProfile] = relationship()


class SupervisionRequest(CreatedAt, Base):
    __tablename__ = "supervision_requests"
    __table_args__ = (
        # A group has at most one supervisor, and waits for one answer at a time.
        Index(
            "uq_supervision_requests_one_open_per_group",
            "group_id",
            unique=True,
            postgresql_where=text("status IN ('pending', 'accepted')"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("project_groups.id", ondelete="CASCADE"))
    supervisor_id: Mapped[int] = mapped_column(ForeignKey("supervisor_profiles.user_id"), index=True)
    status: Mapped[RequestStatus] = mapped_column(choice(RequestStatus, "status"))
    message: Mapped[str] = mapped_column(String(500))
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    group: Mapped[ProjectGroup] = relationship(back_populates="requests")
    supervisor: Mapped[SupervisorProfile] = relationship()
