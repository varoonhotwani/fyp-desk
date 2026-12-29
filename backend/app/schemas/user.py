from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, Field, StringConstraints

from app.models import Role
from app.schemas.common import Name, Out, text

Email = Annotated[EmailStr, AfterValidator(str.lower)]
Password = Annotated[str, Field(min_length=10, max_length=128)]
StudentNo = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[0-9]{4,10}$")]


class RegisterIn(BaseModel):
    full_name: Name
    email: Email
    password: Password
    student_no: StudentNo
    program: Annotated[str, text(2, 60)]


class LoginIn(BaseModel):
    email: Email
    password: Annotated[str, Field(max_length=128)]


class SupervisorIn(BaseModel):
    full_name: Name
    email: Email
    password: Password
    department: Annotated[str, text(2, 100)]
    max_groups: Annotated[int, Field(ge=0, le=20)] = 5


class SupervisorLimitIn(BaseModel):
    max_groups: Annotated[int, Field(ge=0, le=20)]


class ActiveIn(BaseModel):
    is_active: bool


class UserOut(Out):
    id: int
    full_name: str
    email: str
    role: Role
    is_active: bool


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class SupervisorOut(BaseModel):
    id: int
    full_name: str
    department: str
    max_groups: int
    current_groups: int
