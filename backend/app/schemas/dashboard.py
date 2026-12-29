from pydantic import BaseModel

from app.schemas.group import GroupOut, InvitationOut, RequestOut
from app.schemas.milestone import MilestoneOut, SubmissionOut
from app.schemas.proposal import ProposalOut


class StudentDashboard(BaseModel):
    group: GroupOut | None
    invitations: list[InvitationOut]
    milestones: list[MilestoneOut]
    submissions: list[SubmissionOut]


class SupervisorDashboard(BaseModel):
    max_groups: int
    groups: list[GroupOut]
    requests: list[RequestOut]
    proposals: list[ProposalOut]
    submissions: list[SubmissionOut]


class CoordinatorDashboard(BaseModel):
    total_groups: int
    groups_without_supervisor: int
    approved_projects: int
    proposals: list[ProposalOut]
