"""Shared dependencies: database session, current user and role checks."""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import NotAllowed, NotSignedIn
from app.core.security import read_access_token
from app.models import Role, User

bearer = HTTPBearer(auto_error=False, description="Paste the access_token returned by /api/auth/login")

Db = Annotated[Session, Depends(get_db)]


def get_current_user(db: Db, credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> User:
    user_id = read_access_token(credentials.credentials) if credentials else None
    # The user is read on every request, so deactivating an account works at once.
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        raise NotSignedIn("Sign in to continue.")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(role: Role) -> Callable[[User], User]:
    def check(user: CurrentUser) -> User:
        if user.role != role:
            raise NotAllowed(f"Only a {role.value} can do this.")
        return user

    return check


Student = Annotated[User, Depends(require_role(Role.STUDENT))]
Supervisor = Annotated[User, Depends(require_role(Role.SUPERVISOR))]
Coordinator = Annotated[User, Depends(require_role(Role.COORDINATOR))]
