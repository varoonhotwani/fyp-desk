from fastapi import APIRouter, status

from app.core.deps import CurrentUser, Db, Student, Supervisor
from app.schemas.group import GroupIn, GroupOut, InviteIn, RequestOut, SupervisionRequestIn
from app.services import groups

router = APIRouter(tags=["Groups and supervision"])


@router.post("/groups", status_code=status.HTTP_201_CREATED)
def create_group(data: GroupIn, db: Db, student: Student) -> GroupOut:
    """Create a group. The student who creates it becomes the leader."""
    return groups.group_out(db, groups.create_group(db, data.name, student))


@router.get("/groups/{group_id}")
def get_group(group_id: int, db: Db, user: CurrentUser) -> GroupOut:
    return groups.group_out(db, groups.get_visible_group(db, group_id, user))


@router.post("/groups/{group_id}/invitations", status_code=status.HTTP_201_CREATED)
def invite_student(group_id: int, data: InviteIn, db: Db, student: Student) -> GroupOut:
    """Invite a student by ID. Leader only, and at most four students in a group."""
    return groups.group_out(db, groups.invite(db, group_id, data.student_no, student))


@router.post("/invitations/{invitation_id}/accept", status_code=status.HTTP_204_NO_CONTENT)
def accept_invitation(invitation_id: int, db: Db, student: Student) -> None:
    groups.answer_invitation(db, invitation_id, True, student)


@router.post("/invitations/{invitation_id}/decline", status_code=status.HTTP_204_NO_CONTENT)
def decline_invitation(invitation_id: int, db: Db, student: Student) -> None:
    groups.answer_invitation(db, invitation_id, False, student)


@router.delete("/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_invitation(invitation_id: int, db: Db, student: Student) -> None:
    groups.cancel_invitation(db, invitation_id, student)


@router.post("/groups/{group_id}/supervision-requests", status_code=status.HTTP_201_CREATED)
def request_supervisor(group_id: int, data: SupervisionRequestIn, db: Db, student: Student) -> RequestOut:
    return groups.request_out(groups.request_supervisor(db, group_id, data, student))


@router.post("/supervision-requests/{request_id}/accept")
def accept_request(request_id: int, db: Db, supervisor: Supervisor) -> RequestOut:
    """Accept a group, if the supervisor's limit allows it."""
    return groups.request_out(groups.answer_request(db, request_id, True, supervisor))


@router.post("/supervision-requests/{request_id}/decline")
def decline_request(request_id: int, db: Db, supervisor: Supervisor) -> RequestOut:
    return groups.request_out(groups.answer_request(db, request_id, False, supervisor))
