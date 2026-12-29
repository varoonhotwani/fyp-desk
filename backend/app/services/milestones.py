"""Milestones, submissions and marks."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotAllowed, NotFound
from app.models import Evaluation, Milestone, ProjectGroup, Submission, User
from app.schemas.milestone import EvaluationIn, EvaluationOut, MilestoneIn, SubmissionOut
from app.services import groups


def list_milestones(db: Session) -> list[Milestone]:
    return list(db.scalars(select(Milestone).order_by(Milestone.due_at)))


def create_milestone(db: Session, data: MilestoneIn, user: User) -> Milestone:
    milestone = Milestone(**data.model_dump(), created_by=user.id)
    db.add(milestone)
    db.commit()
    return milestone


def update_milestone(db: Session, milestone_id: int, data: MilestoneIn) -> Milestone:
    milestone = _get(db, milestone_id, lock=True)
    highest = db.scalar(
        select(func.max(Evaluation.marks)).join(Submission).where(Submission.milestone_id == milestone_id)
    )
    if highest is not None and data.max_marks < highest:
        raise Conflict(f"A group already has {highest} marks, so the maximum cannot be lower.")
    for field, value in data.model_dump().items():
        setattr(milestone, field, value)
    db.commit()
    return milestone


def delete_milestone(db: Session, milestone_id: int) -> None:
    db.delete(_get(db, milestone_id))
    try:
        db.commit()
    except IntegrityError as error:  # submissions still point to it
        db.rollback()
        raise Conflict("Groups have already submitted work for this milestone.") from error


def submission_out(submission: Submission) -> SubmissionOut:
    evaluation = submission.evaluation
    return SubmissionOut(
        id=submission.id,
        milestone_id=submission.milestone_id,
        milestone_title=submission.milestone.title,
        max_marks=submission.milestone.max_marks,
        group_id=submission.group_id,
        group_name=submission.group.name,
        attempt_no=submission.attempt_no,
        link_url=submission.link_url,
        submitted_at=submission.submitted_at,
        is_late=submission.is_late,
        evaluation=EvaluationOut(
            marks=float(evaluation.marks),
            feedback=evaluation.feedback,
            evaluator_name=evaluation.evaluator.full_name,
            created_at=evaluation.created_at,
        )
        if evaluation
        else None,
    )


def submit_work(db: Session, milestone_id: int, link_url: str, user: User) -> Submission:
    member = groups.membership(db, user.id)
    if member is None:
        raise Conflict("Join a group before submitting work.")
    _get(db, milestone_id)
    db.get(ProjectGroup, member.group_id, with_for_update=True)
    if groups.supervisor_id_of(db, member.group_id) is None:
        raise Conflict("Your group needs a supervisor before it can submit work.")
    previous = _latest_attempt(db, milestone_id, member.group_id)
    if previous and previous.evaluation:
        raise Conflict("This milestone has already been marked.")
    submission = Submission(
        milestone_id=milestone_id,
        group_id=member.group_id,
        attempt_no=previous.attempt_no + 1 if previous else 1,
        link_url=link_url,
        submitted_by=user.id,
    )
    db.add(submission)
    db.commit()
    return submission


def list_submissions(db: Session, group_id: int, user: User) -> list[Submission]:
    groups.get_visible_group(db, group_id, user)
    return list(
        db.scalars(select(Submission).where(Submission.group_id == group_id).order_by(Submission.id.desc()))
    )


def evaluate(db: Session, submission_id: int, data: EvaluationIn, supervisor: User) -> Submission:
    """Save marks, or correct marks that were saved before."""
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise NotFound("Submission not found.")
    if groups.supervisor_id_of(db, submission.group_id) != supervisor.id:
        raise NotAllowed("You can only mark groups that you supervise.")
    # The group lock stops a new attempt from arriving while this one is being marked.
    db.get(ProjectGroup, submission.group_id, with_for_update=True)
    milestone = _get(db, submission.milestone_id, lock=True)
    if _latest_attempt(db, milestone.id, submission.group_id).id != submission.id:
        raise Conflict("The group has sent a newer attempt. Mark that one instead.")
    if data.marks > milestone.max_marks:
        raise Conflict(f"The maximum for this milestone is {milestone.max_marks} marks.")
    if submission.evaluation is None:
        submission.evaluation = Evaluation(evaluator_id=supervisor.id)
    submission.evaluation.marks = data.marks
    submission.evaluation.feedback = data.feedback
    db.commit()
    return submission


def unmarked_submissions(db: Session, supervisor: User) -> list[Submission]:
    """The latest attempt of each milestone that still needs marks."""
    latest = (
        select(func.max(Submission.id))
        .where(Submission.group_id.in_(groups.supervised_group_ids(supervisor.id)))
        .group_by(Submission.group_id, Submission.milestone_id)
    )
    return list(
        db.scalars(
            select(Submission)
            .outerjoin(Evaluation)
            .where(Submission.id.in_(latest), Evaluation.id.is_(None))
            .order_by(Submission.submitted_at)
        )
    )


def _get(db: Session, milestone_id: int, lock: bool = False) -> Milestone:
    milestone = db.get(Milestone, milestone_id, with_for_update=lock or None)
    if milestone is None:
        raise NotFound("Milestone not found.")
    return milestone


def _latest_attempt(db: Session, milestone_id: int, group_id: int) -> Submission | None:
    return db.scalar(
        select(Submission)
        .where(Submission.milestone_id == milestone_id, Submission.group_id == group_id)
        .order_by(Submission.attempt_no.desc())
        .limit(1)
    )
