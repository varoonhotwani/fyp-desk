from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import CreatedAt, choice
from app.models.group import ProjectGroup
from app.models.user import User


class ProposalStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    ENDORSED = "endorsed"
    APPROVED = "approved"
    CHANGES_REQUESTED = "changes_requested"
    REJECTED = "rejected"


class Decision(StrEnum):
    ENDORSE = "endorse"
    APPROVE = "approve"
    REQUEST_CHANGES = "request_changes"
    REJECT = "reject"


class ProposalVersion(Base):
    """One version of a proposal. It cannot be edited after it is submitted."""

    __tablename__ = "proposal_versions"
    __table_args__ = (UniqueConstraint("group_id", "version_no"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("project_groups.id", ondelete="CASCADE"))
    version_no: Mapped[int]
    title: Mapped[str] = mapped_column(String(200))
    abstract: Mapped[str] = mapped_column(Text)
    status: Mapped[ProposalStatus] = mapped_column(choice(ProposalStatus, "status"))
    submitted_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    group: Mapped[ProjectGroup] = relationship()
    reviews: Mapped[list["ProposalReview"]] = relationship(back_populates="version", order_by="ProposalReview.id")


class ProposalReview(CreatedAt, Base):
    __tablename__ = "proposal_reviews"
    __table_args__ = (UniqueConstraint("version_id", "reviewer_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("proposal_versions.id", ondelete="CASCADE"))
    reviewer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    decision: Mapped[Decision] = mapped_column(choice(Decision, "decision"))
    comments: Mapped[str] = mapped_column(Text)

    version: Mapped[ProposalVersion] = relationship(back_populates="reviews")
    reviewer: Mapped[User] = relationship()
