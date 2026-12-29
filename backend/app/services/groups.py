"""Project groups, invitations and supervision requests."""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotAllowed, NotFound
from app.models import (
    GroupMember,
    MemberStatus,
    ProjectGroup,
    ProposalStatus,
    ProposalVersion,
    RequestStatus,
    Role,
    StudentProfile,
    SupervisionRequest,
    SupervisorProfile,
    User,
)
from app.schemas.group import GroupOut, InvitationOut, MemberOut, RequestOut, SupervisionRequestIn
from app.services.users import accepted_groups

MAX_GROUP_SIZE = 4


# ---------- Reading ----------


def membership(db: Session, student_id: int) -> GroupMember | None:
    """The student's place in the one group that they belong to."""
    return db.scalar(
        select(GroupMember).where(
            GroupMember.student_id == student_id, GroupMember.status == MemberStatus.ACCEPTED
        )
    )


def supervisor_id_of(db: Session, group_id: int) -> int | None:
    return db.scalar(
        select(SupervisionRequest.supervisor_id).where(
            SupervisionRequest.group_id == group_id, SupervisionRequest.status == RequestStatus.ACCEPTED
        )
    )


def supervised_group_ids(supervisor_id: int):
    """A subquery with the groups of one supervisor."""
    return select(SupervisionRequest.group_id).where(
        SupervisionRequest.supervisor_id == supervisor_id,
        SupervisionRequest.status == RequestStatus.ACCEPTED,
    )


def require_member(db: Session, group_id: int, user: User) -> GroupMember:
    member = membership(db, user.id)
    if member is None or member.group_id != group_id:
        raise NotAllowed("You are not a member of this group.")
    return member


def require_leader(db: Session, group_id: int, user: User) -> None:
    if not require_member(db, group_id, user).is_leader:
        raise NotAllowed("Only the group leader can do this.")


def get_visible_group(db: Session, group_id: int, user: User) -> ProjectGroup:
    """Ownership check: members, the group's supervisor (or one it has asked) and the coordinator."""
    group = db.get(ProjectGroup, group_id)
    if group is None:
        raise NotFound("Group not found.")
    if user.role == Role.STUDENT:
        require_member(db, group_id, user)
    elif user.role == Role.SUPERVISOR:
        linked = any(r.supervisor_id == user.id and r.status != RequestStatus.DECLINED for r in group.requests)
        if not linked:
            raise NotAllowed("This group is not assigned to you.")
    return group


def group_out(db: Session, group: ProjectGroup) -> GroupOut:
    accepted = next((r for r in group.requests if r.status == RequestStatus.ACCEPTED), None)
    versions = db.scalars(
        select(ProposalVersion)
        .where(ProposalVersion.group_id == group.id)
        .order_by(ProposalVersion.version_no.desc())
    ).all()
    approved = next((v for v in versions if v.status == ProposalStatus.APPROVED), None)
    return GroupOut(
        id=group.id,
        name=group.name,
        members=[
            MemberOut(
                id=m.id,
                student_id=m.student_id,
                full_name=m.student.user.full_name,
                student_no=m.student.student_no,
                is_leader=m.is_leader,
                status=m.status,
            )
            for m in group.members
        ],
        supervisor_id=accepted.supervisor_id if accepted else None,
        supervisor_name=accepted.supervisor.user.full_name if accepted else None,
        latest_request=request_out(group.requests[-1]) if group.requests else None,
        official_title=approved.title if approved else None,
        current_title=versions[0].title if versions else None,
        proposal_status=versions[0].status if versions else None,
    )


def request_out(request: SupervisionRequest) -> RequestOut:
    return RequestOut(
        id=request.id,
        group_id=request.group_id,
        group_name=request.group.name,
        supervisor_id=request.supervisor_id,
        supervisor_name=request.supervisor.user.full_name,
        status=request.status,
        message=request.message,
        created_at=request.created_at,
        decided_at=request.decided_at,
    )


# ---------- Groups and invitations ----------


def create_group(db: Session, name: str, user: User) -> ProjectGroup:
    if membership(db, user.id):
        raise Conflict("You already belong to a group.")
    group = ProjectGroup(name=name)
    group.members.append(
        GroupMember(student_id=user.id, is_leader=True, status=MemberStatus.ACCEPTED, joined_at=datetime.now(UTC))
    )
    db.add(group)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise Conflict("This group name is taken, or you already belong to a group.") from error
    return group


def invite(db: Session, group_id: int, student_no: str, user: User) -> ProjectGroup:
    require_leader(db, group_id, user)
    # Locking the group makes two invitations sent together count one after the other.
    group = db.get(ProjectGroup, group_id, with_for_update=True)
    if len(group.members) >= MAX_GROUP_SIZE:
        raise Conflict(f"A group can have at most {MAX_GROUP_SIZE} students, including open invitations.")
    student = db.scalar(select(StudentProfile).where(StudentProfile.student_no == student_no))
    if student is None or not student.user.is_active:
        raise NotFound("No student is registered with this ID.")
    if any(m.student_id == student.user_id for m in group.members):
        raise Conflict("This student is already in the group or invited.")
    if membership(db, student.user_id):
        raise Conflict("This student already belongs to another group.")
    group.members.append(GroupMember(student_id=student.user_id, status=MemberStatus.INVITED))
    db.commit()
    return group


def list_invitations(db: Session, user: User) -> list[InvitationOut]:
    rows = db.scalars(
        select(GroupMember).where(GroupMember.student_id == user.id, GroupMember.status == MemberStatus.INVITED)
    )
    return [
        InvitationOut(
            id=m.id,
            group_id=m.group_id,
            group_name=m.group.name,
            invited_by=next(x.student.user.full_name for x in m.group.members if x.is_leader),
        )
        for m in rows
    ]


def answer_invitation(db: Session, invitation_id: int, accept: bool, user: User) -> None:
    invitation = db.get(GroupMember, invitation_id, with_for_update=True)
    if invitation is None or invitation.status != MemberStatus.INVITED or invitation.student_id != user.id:
        raise NotFound("Invitation not found.")
    if not accept:
        db.delete(invitation)
        db.commit()
        return
    if membership(db, user.id):
        raise Conflict("You already belong to a group.")
    invitation.status = MemberStatus.ACCEPTED
    invitation.joined_at = datetime.now(UTC)
    try:
        db.commit()
    except IntegrityError as error:  # the partial unique index stopped a second group
        db.rollback()
        raise Conflict("You already belong to a group.") from error


def cancel_invitation(db: Session, invitation_id: int, user: User) -> None:
    invitation = db.get(GroupMember, invitation_id, with_for_update=True)
    if invitation is None or invitation.status != MemberStatus.INVITED:
        raise NotFound("Invitation not found.")
    require_leader(db, invitation.group_id, user)
    db.delete(invitation)
    db.commit()


# ---------- Supervision ----------


def request_supervisor(db: Session, group_id: int, data: SupervisionRequestIn, user: User) -> SupervisionRequest:
    require_leader(db, group_id, user)
    profile = db.get(SupervisorProfile, data.supervisor_id)
    if profile is None or not profile.user.is_active:
        raise NotFound("Supervisor not found.")
    if accepted_groups(db, profile.user_id) >= profile.max_groups:
        raise Conflict("This supervisor has no room for another group.")
    request = SupervisionRequest(
        group_id=group_id,
        supervisor_id=profile.user_id,
        status=RequestStatus.PENDING,
        message=data.message,
    )
    db.add(request)
    try:
        db.commit()
    except IntegrityError as error:  # one pending or accepted request per group
        db.rollback()
        raise Conflict("Your group already has a supervisor or a pending request.") from error
    return request


def pending_requests(db: Session, supervisor: User) -> list[RequestOut]:
    rows = db.scalars(
        select(SupervisionRequest)
        .where(
            SupervisionRequest.supervisor_id == supervisor.id,
            SupervisionRequest.status == RequestStatus.PENDING,
        )
        .order_by(SupervisionRequest.id)
    )
    return [request_out(r) for r in rows]


def answer_request(db: Session, request_id: int, accept: bool, supervisor: User) -> SupervisionRequest:
    # Every acceptance locks the supervisor's row first, so two cannot pass the limit check together.
    profile = db.get(SupervisorProfile, supervisor.id, with_for_update=True)
    request = db.get(SupervisionRequest, request_id, with_for_update=True)
    if request is None:
        raise NotFound("Request not found.")
    if request.supervisor_id != supervisor.id:
        raise NotAllowed("This request was sent to another supervisor.")
    if request.status != RequestStatus.PENDING:
        raise Conflict("This request has already been answered.")
    if accept and accepted_groups(db, supervisor.id) >= profile.max_groups:
        raise Conflict(f"You have reached your limit of {profile.max_groups} groups.")
    request.status = RequestStatus.ACCEPTED if accept else RequestStatus.DECLINED
    request.decided_at = datetime.now(UTC)
    db.commit()
    return request
