from fastapi import APIRouter, status

from app.core.deps import CurrentUser, Db, Student
from app.schemas.proposal import ProposalIn, ProposalOut, ReviewIn
from app.services import proposals

router = APIRouter(tags=["Proposals"])


@router.get("/groups/{group_id}/proposals")
def list_versions(group_id: int, db: Db, user: CurrentUser) -> list[ProposalOut]:
    """Every version with its reviews, newest first. Drafts are shown only to the group."""
    return [proposals.proposal_out(v) for v in proposals.list_versions(db, group_id, user)]


@router.post("/groups/{group_id}/proposals", status_code=status.HTTP_201_CREATED)
def create_version(group_id: int, data: ProposalIn, db: Db, student: Student) -> ProposalOut:
    """Start a new version as a draft."""
    return proposals.proposal_out(proposals.create_version(db, group_id, data, student))


@router.put("/proposals/{version_id}")
def edit_draft(version_id: int, data: ProposalIn, db: Db, student: Student) -> ProposalOut:
    return proposals.proposal_out(proposals.edit_draft(db, version_id, data, student))


@router.post("/proposals/{version_id}/submit")
def submit(version_id: int, db: Db, student: Student) -> ProposalOut:
    """Send the draft to the supervisor. It cannot be edited afterwards."""
    return proposals.proposal_out(proposals.submit(db, version_id, student))


@router.post("/proposals/{version_id}/reviews", status_code=status.HTTP_201_CREATED)
def review(version_id: int, data: ReviewIn, db: Db, user: CurrentUser) -> ProposalOut:
    """The supervisor endorses first, then the coordinator approves. Both can return or reject."""
    return proposals.proposal_out(proposals.review(db, version_id, data, user))
