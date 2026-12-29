from datetime import datetime
from typing import Annotated

from pydantic import BaseModel

from app.models import MemberStatus, ProposalStatus, RequestStatus
from app.schemas.common import Out, text
from app.schemas.user import StudentNo


class GroupIn(BaseModel):
    name: Annotated[str, text(3, 80)]


class InviteIn(BaseModel):
    student_no: StudentNo


class SupervisionRequestIn(BaseModel):
    supervisor_id: int
    message: Annotated[str, text(10, 500)]


class MemberOut(BaseModel):
    id: int
    student_id: int
    full_name: str
    student_no: str
    is_leader: bool
    status: MemberStatus


class RequestOut(BaseModel):
    id: int
    group_id: int
    group_name: str
    supervisor_id: int
    supervisor_name: str
    status: RequestStatus
    message: str
    created_at: datetime
    decided_at: datetime | None


class GroupOut(BaseModel):
    id: int
    name: str
    members: list[MemberOut]
    supervisor_id: int | None
    supervisor_name: str | None
    latest_request: RequestOut | None
    # Title of the latest approved version. There is no second copy to go out of date.
    official_title: str | None
    # Title and status of the newest version, approved or not.
    current_title: str | None
    proposal_status: ProposalStatus | None


class InvitationOut(Out):
    id: int
    group_id: int
    group_name: str
    invited_by: str
