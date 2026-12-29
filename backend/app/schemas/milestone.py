from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, Field, HttpUrl, UrlConstraints

from app.schemas.common import Out, text


class MilestoneIn(BaseModel):
    title: Annotated[str, text(3, 120)]
    description: Annotated[str, text(5, 2000)]
    due_at: AwareDatetime
    max_marks: Annotated[int, Field(ge=1, le=100)]


class MilestoneOut(Out):
    id: int
    title: str
    description: str
    due_at: datetime
    max_marks: int


class SubmissionIn(BaseModel):
    link_url: Annotated[HttpUrl, UrlConstraints(max_length=500, allowed_schemes=["https"])]


class EvaluationIn(BaseModel):
    marks: Annotated[Decimal, Field(ge=0, le=100, decimal_places=1)]
    feedback: Annotated[str, text(5, 3000)]


class EvaluationOut(BaseModel):
    marks: float
    feedback: str
    evaluator_name: str
    created_at: datetime


class SubmissionOut(BaseModel):
    id: int
    milestone_id: int
    milestone_title: str
    max_marks: int
    group_id: int
    group_name: str
    attempt_no: int
    link_url: str
    submitted_at: datetime
    is_late: bool
    evaluation: EvaluationOut | None
