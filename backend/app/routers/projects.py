from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.core.deps import Coordinator, CurrentUser, Db
from app.models import ProposalStatus, Role
from app.schemas.dashboard import CoordinatorDashboard, StudentDashboard, SupervisorDashboard
from app.schemas.group import GroupOut
from app.services import dashboard, projects

router = APIRouter(tags=["Dashboard and projects"])


@router.get("/dashboard")
def get_dashboard(db: Db, user: CurrentUser) -> StudentDashboard | SupervisorDashboard | CoordinatorDashboard:
    """The pending work of the signed-in user. Its shape depends on the role."""
    if user.role == Role.STUDENT:
        return dashboard.for_student(db, user)
    if user.role == Role.SUPERVISOR:
        return dashboard.for_supervisor(db, user)
    return dashboard.for_coordinator(db, user)


@router.get("/projects")
def list_projects(
    db: Db,
    _: Coordinator,
    search: Annotated[str, Query(max_length=100)] = "",
    status: ProposalStatus | None = None,
    supervisor_id: int | None = None,
) -> list[GroupOut]:
    return projects.list_projects(db, search, status, supervisor_id)


@router.get("/projects/export.csv", response_class=Response, responses={200: {"content": {"text/csv": {}}}})
def export_projects(db: Db, _: Coordinator) -> Response:
    content = projects.to_csv(projects.list_projects(db))
    # The byte order mark makes Excel read names in UTF-8.
    return Response(
        "\ufeff" + content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="projects.csv"'},
    )
