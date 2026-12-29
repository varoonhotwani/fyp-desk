from typing import Annotated

from fastapi import APIRouter, Cookie, Response, status

from app.core.config import get_settings
from app.core.deps import CurrentUser, Db
from app.core.security import create_access_token
from app.models import User
from app.schemas.user import LoginIn, RegisterIn, TokenOut, UserOut
from app.services import auth

router = APIRouter(prefix="/auth", tags=["Authentication"])

COOKIE = "refresh_token"
COOKIE_PATH = "/api/auth"
RefreshCookie = Annotated[str | None, Cookie(alias=COOKIE, include_in_schema=False)]


def _token_response(response: Response, user: User, refresh_token: str) -> TokenOut:
    settings = get_settings()
    response.set_cookie(
        COOKIE,
        refresh_token,
        max_age=settings.refresh_token_days * 24 * 3600,
        path=COOKIE_PATH,
        httponly=True,  # page scripts cannot read it
        secure=settings.cookie_secure,
        samesite="strict",  # other websites cannot make the browser send it
    )
    response.headers["Cache-Control"] = "no-store"
    return TokenOut(access_token=create_access_token(user.id, user.role.value), user=UserOut.model_validate(user))


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn, db: Db):
    """Create a student account. Supervisor accounts are created by the coordinator."""
    return auth.register_student(db, data)


@router.post("/login")
def login(data: LoginIn, response: Response, db: Db) -> TokenOut:
    """Return an access token, and set the refresh token as an HttpOnly cookie."""
    user, refresh_token = auth.sign_in(db, data)
    return _token_response(response, user, refresh_token)


@router.post("/refresh")
def refresh(response: Response, db: Db, refresh_token: RefreshCookie = None) -> TokenOut:
    """Swap the refresh cookie for a new access token and a new refresh cookie."""
    user, new_token = auth.refresh(db, refresh_token)
    return _token_response(response, user, new_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response, db: Db, refresh_token: RefreshCookie = None) -> None:
    auth.sign_out(db, refresh_token)
    response.delete_cookie(COOKIE, path=COOKIE_PATH)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user
