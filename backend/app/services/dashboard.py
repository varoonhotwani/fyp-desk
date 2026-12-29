"""What each role needs to see first."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ProjectGroup, User
from app.schemas.dashboard import CoordinatorDashboard, StudentDashboard, SupervisorDashboard
from app.services import groups, milestones, projects, proposals


def for_student(db: Session, user: User) -> StudentDashboard:
    member = groups.membership(db, user.id)
    return StudentDashboard(
        group=groups.group_out(db, member.group) if member else None,
        invitations=[] if member else groups.list_invitations(db, user),
        milestones=milestones.list_milestones(db),
        submissions=[milestones.submission_out(s) for s in milestones.list_submissions(db, member.group_id, user)]
        if member
        else [],
    )


def for_supervisor(db: Session, user: User) -> SupervisorDashboard:
    own = select(ProjectGroup).where(ProjectGroup.id.in_(groups.supervised_group_ids(user.id)))
    return SupervisorDashboard(
        max_groups=user.supervisor.max_groups,
        groups=[groups.group_out(db, g) for g in db.scalars(own.order_by(ProjectGroup.name))],
        requests=groups.pending_requests(db, user),
        proposals=[proposals.proposal_out(v) for v in proposals.waiting_for(db, user)],
        submissions=[milestones.submission_out(s) for s in milestones.unmarked_submissions(db, user)],
    )


def for_coordinator(db: Session, user: User) -> CoordinatorDashboard:
    everything = projects.list_projects(db)
    return CoordinatorDashboard(
        total_groups=len(everything),
        groups_without_supervisor=sum(g.supervisor_id is None for g in everything),
        approved_projects=sum(g.official_title is not None for g in everything),
        proposals=[proposals.proposal_out(v) for v in proposals.waiting_for(db, user)],
    )
