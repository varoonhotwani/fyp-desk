from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, model_validator

from app.models import Decision, ProposalStatus
from app.schemas.common import text


class ProposalIn(BaseModel):
    title: Annotated[str, text(10, 200)]
    abstract: Annotated[str, text(50, 5000)]


class ReviewIn(BaseModel):
    decision: Decision
    comments: Annotated[str, text(0, 3000)] = ""

    @model_validator(mode="after")
    def explain_negative_decisions(self) -> "ReviewIn":
        if self.decision in (Decision.REQUEST_CHANGES, Decision.REJECT) and len(self.comments) < 10:
            raise ValueError("Explain the decision in at least 10 characters.")
        return self


class ReviewOut(BaseModel):
    id: int
    reviewer_name: str
    decision: Decision
    comments: str
    created_at: datetime


class ProposalOut(BaseModel):
    id: int
    group_id: int
    group_name: str
    version_no: int
    title: str
    abstract: str
    status: ProposalStatus
    submitted_at: datetime | None
    reviews: list[ReviewOut]
