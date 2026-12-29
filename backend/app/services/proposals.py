"""Proposal versions and the stages that they move through.

draft -> submitted -> endorsed -> approved
             |            |
             +------------+--> changes_requested or rejected
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotAllowed, NotFound
from app.models import (
    Decision,
    ProjectGroup,
    ProposalReview,
    ProposalStatus,
    ProposalVersion,
    Role,
    User,
)
from app.schemas.proposal import ProposalIn, ProposalOut, ReviewIn, ReviewOut
from app.services import groups

OPEN = (ProposalStatus.DRAFT, ProposalStatus.SUBMITTED, ProposalStatus.ENDORSED)

# (reviewer role, current status) -> decisions allowed there, and the status that each one leads to
TRANSITIONS = {
    (Role.SUPERVISOR, ProposalStatus.SUBMITTED): {
        Decision.ENDORSE: ProposalStatus.ENDORSED,
        Decision.REQUEST_CHANGES: ProposalStatus.CHANGES_REQUESTED,
        Decision.REJECT: ProposalStatus.REJECTED,
    },
    (Role.COORDINATOR, ProposalStatus.ENDORSED): {
        Decision.APPROVE: ProposalStatus.APPROVED,
        Decision.REQUEST_CHANGES: ProposalStatus.CHANGES_REQUESTED,
        Decision.REJECT: ProposalStatus.REJECTED,
    },
}


def proposal_out(version: ProposalVersion) -> ProposalOut:
    return ProposalOut(
        id=version.id,
        group_id=version.group_id,
        group_name=version.group.name,
        version_no=version.version_no,
        title=version.title,
        abstract=version.abstract,
        status=version.status,
        submitted_at=version.submitted_at,
        reviews=[
            ReviewOut(
                id=r.id,
                reviewer_name=r.reviewer.full_name,
                decision=r.decision,
                comments=r.comments,
                created_at=r.created_at,
            )
            for r in version.reviews
        ],
    )


def list_versions(db: Session, group_id: int, user: User) -> list[ProposalVersion]:
    groups.get_visible_group(db, group_id, user)
    query = select(ProposalVersion).where(ProposalVersion.group_id == group_id)
    if user.role != Role.STUDENT:  # a draft is private to the group
        query = query.where(ProposalVersion.status != ProposalStatus.DRAFT)
    return list(db.scalars(query.order_by(ProposalVersion.version_no.desc())))


def create_version(db: Session, group_id: int, data: ProposalIn, user: User) -> ProposalVersion:
    groups.require_member(db, group_id, user)
    db.get(ProjectGroup, group_id, with_for_update=True)
    latest = db.scalar(
        select(ProposalVersion)
        .where(ProposalVersion.group_id == group_id)
        .order_by(ProposalVersion.version_no.desc())
        .limit(1)
    )
    if latest and latest.status in OPEN:
        raise Conflict("Finish the current version before starting a new one.")
    version = ProposalVersion(
        group_id=group_id,
        version_no=latest.version_no + 1 if latest else 1,
        title=data.title,
        abstract=data.abstract,
        status=ProposalStatus.DRAFT,
    )
    db.add(version)
    db.commit()
    return version


def edit_draft(db: Session, version_id: int, data: ProposalIn, user: User) -> ProposalVersion:
    version = _own_draft(db, version_id, user)
    version.title = data.title
    version.abstract = data.abstract
    db.commit()
    return version


def submit(db: Session, version_id: int, user: User) -> ProposalVersion:
    version = _own_draft(db, version_id, user)
    if groups.supervisor_id_of(db, version.group_id) is None:
        raise Conflict("Your group needs a supervisor before it can submit a proposal.")
    version.status = ProposalStatus.SUBMITTED
    version.submitted_by = user.id
    version.submitted_at = datetime.now(UTC)
    db.commit()
    return version


def review(db: Session, version_id: int, data: ReviewIn, user: User) -> ProposalVersion:
    version = db.get(ProposalVersion, version_id, with_for_update=True)
    if version is None or version.status == ProposalStatus.DRAFT:
        raise NotFound("Proposal not found.")
    if user.role == Role.STUDENT:
        raise NotAllowed("Students cannot review proposals.")
    if user.role == Role.SUPERVISOR and groups.supervisor_id_of(db, version.group_id) != user.id:
        raise NotAllowed("You can only review proposals of groups that you supervise.")

    allowed = TRANSITIONS.get((user.role, version.status))
    if allowed is None:
        raise Conflict("This proposal is not waiting for your review.")
    if data.decision not in allowed:
        raise Conflict(f"A {user.role.value} cannot {data.decision.value.replace('_', ' ')} at this stage.")

    version.status = allowed[data.decision]
    version.reviews.append(ProposalReview(reviewer_id=user.id, decision=data.decision, comments=data.comments))
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise Conflict("You have already reviewed this version.") from error
    return version


def waiting_for(db: Session, user: User) -> list[ProposalVersion]:
    """Proposals that this supervisor or coordinator has to review now."""
    if user.role == Role.COORDINATOR:
        query = select(ProposalVersion).where(ProposalVersion.status == ProposalStatus.ENDORSED)
    else:
        query = select(ProposalVersion).where(
            ProposalVersion.status == ProposalStatus.SUBMITTED,
            ProposalVersion.group_id.in_(groups.supervised_group_ids(user.id)),
        )
    return list(db.scalars(query.order_by(ProposalVersion.submitted_at)))


def _own_draft(db: Session, version_id: int, user: User) -> ProposalVersion:
    version = db.get(ProposalVersion, version_id, with_for_update=True)
    if version is None:
        raise NotFound("Proposal not found.")
    groups.require_member(db, version.group_id, user)
    if version.status != ProposalStatus.DRAFT:
        raise Conflict("A submitted version cannot be changed.")
    return version
