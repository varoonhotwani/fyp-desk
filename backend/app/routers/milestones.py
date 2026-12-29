from fastapi import APIRouter, status

from app.core.deps import Coordinator, CurrentUser, Db, Student, Supervisor
from app.schemas.milestone import EvaluationIn, MilestoneIn, MilestoneOut, SubmissionIn, SubmissionOut
from app.services import milestones

router = APIRouter(tags=["Milestones and marks"])


@router.get("/milestones", response_model=list[MilestoneOut])
def list_milestones(db: Db, _: CurrentUser):
    return milestones.list_milestones(db)


@router.post("/milestones", response_model=MilestoneOut, status_code=status.HTTP_201_CREATED)
def create_milestone(data: MilestoneIn, db: Db, coordinator: Coordinator):
    return milestones.create_milestone(db, data, coordinator)


@router.put("/milestones/{milestone_id}", response_model=MilestoneOut)
def update_milestone(milestone_id: int, data: MilestoneIn, db: Db, _: Coordinator):
    return milestones.update_milestone(db, milestone_id, data)


@router.delete("/milestones/{milestone_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_milestone(milestone_id: int, db: Db, _: Coordinator) -> None:
    milestones.delete_milestone(db, milestone_id)


@router.post("/milestones/{milestone_id}/submissions", status_code=status.HTTP_201_CREATED)
def submit_work(milestone_id: int, data: SubmissionIn, db: Db, student: Student) -> SubmissionOut:
    """Hand in a link for the student's own group. A new link creates a new attempt."""
    submission = milestones.submit_work(db, milestone_id, str(data.link_url), student)
    return milestones.submission_out(submission)


@router.get("/groups/{group_id}/submissions")
def list_submissions(group_id: int, db: Db, user: CurrentUser) -> list[SubmissionOut]:
    return [milestones.submission_out(s) for s in milestones.list_submissions(db, group_id, user)]


@router.put("/submissions/{submission_id}/evaluation")
def evaluate(submission_id: int, data: EvaluationIn, db: Db, supervisor: Supervisor) -> SubmissionOut:
    """Save or correct the marks for the latest attempt. Only the group's own supervisor can do this."""
    return milestones.submission_out(milestones.evaluate(db, submission_id, data, supervisor))
