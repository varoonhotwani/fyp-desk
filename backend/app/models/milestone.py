from datetime import datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.common import CreatedAt
from app.models.group import ProjectGroup
from app.models.user import User


class Milestone(Base):
    __tablename__ = "milestones"
    __table_args__ = (CheckConstraint("max_marks > 0", name="max_marks_positive"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    max_marks: Mapped[int]
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (UniqueConstraint("milestone_id", "group_id", "attempt_no"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    milestone_id: Mapped[int] = mapped_column(ForeignKey("milestones.id"))
    group_id: Mapped[int] = mapped_column(ForeignKey("project_groups.id", ondelete="CASCADE"), index=True)
    attempt_no: Mapped[int]
    link_url: Mapped[str] = mapped_column(String(500))
    submitted_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    milestone: Mapped[Milestone] = relationship()
    group: Mapped[ProjectGroup] = relationship()
    evaluation: Mapped["Evaluation | None"] = relationship(back_populates="submission")

    @property
    def is_late(self) -> bool:
        """Worked out from the two dates, so it stays right if the deadline moves."""
        return self.submitted_at > self.milestone.due_at


class Evaluation(CreatedAt, Base):
    __tablename__ = "evaluations"
    __table_args__ = (CheckConstraint("marks >= 0", name="marks_not_negative"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id", ondelete="CASCADE"), unique=True)
    evaluator_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    marks: Mapped[Decimal] = mapped_column(Numeric(5, 1))
    feedback: Mapped[str] = mapped_column(Text)

    submission: Mapped[Submission] = relationship(back_populates="evaluation")
    evaluator: Mapped[User] = relationship()
