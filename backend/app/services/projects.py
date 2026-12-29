"""The coordinator's list of all projects, and the CSV export."""

import csv
import io

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import MemberStatus, ProjectGroup, ProposalStatus
from app.schemas.group import GroupOut
from app.services.groups import group_out


def list_projects(
    db: Session, search: str = "", status: ProposalStatus | None = None, supervisor_id: int | None = None
) -> list[GroupOut]:
    found = [group_out(db, g) for g in db.scalars(select(ProjectGroup).order_by(ProjectGroup.name))]
    if status:
        found = [g for g in found if g.proposal_status == status]
    if supervisor_id:
        found = [g for g in found if g.supervisor_id == supervisor_id]
    if word := search.strip().lower():
        found = [g for g in found if word in _searchable(g)]
    return found


def to_csv(projects: list[GroupOut]) -> str:
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["Group", "Official title", "Proposal status", "Supervisor", "Members"])
    for g in projects:
        members = "; ".join(
            f"{m.full_name} ({m.student_no})" for m in g.members if m.status == MemberStatus.ACCEPTED
        )
        row = [
            g.name,
            g.official_title or "",
            g.proposal_status or "not started",
            g.supervisor_name or "",
            members,
        ]
        writer.writerow([_safe_cell(value) for value in row])
    return out.getvalue()


def _searchable(group: GroupOut) -> str:
    people = [f"{m.full_name} {m.student_no}" for m in group.members]
    return " ".join([group.name, group.official_title or "", group.current_title or "", *people]).lower()


def _safe_cell(value: str) -> str:
    """Stop Excel from running a cell that a user typed as a formula."""
    return "'" + value if value.startswith(("=", "+", "-", "@", "\t", "\r")) else value
