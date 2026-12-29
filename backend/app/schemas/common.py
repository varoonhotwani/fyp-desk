from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


def text(min_length: int, max_length: int) -> StringConstraints:
    """Trimmed text, so that a value made only of spaces is rejected."""
    return StringConstraints(strip_whitespace=True, min_length=min_length, max_length=max_length)


Name = Annotated[str, text(2, 100)]


class Out(BaseModel):
    """Base for responses that are built from database objects."""

    model_config = ConfigDict(from_attributes=True)


class ErrorOut(BaseModel):
    detail: str
