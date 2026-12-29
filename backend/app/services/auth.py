"""Registration, sign-in and refresh tokens."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import Conflict, NotSignedIn
from app.core.security import hash_password, hash_refresh_token, new_refresh_token, verify_password
from app.models import RefreshToken, Role, StudentProfile, User
from app.schemas.user import LoginIn, RegisterIn


def register_student(db: Session, data: RegisterIn) -> User:
    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=Role.STUDENT,
        student=StudentProfile(student_no=data.student_no, program=data.program),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise Conflict("An account with this email or student ID already exists.") from error
    return user


def sign_in(db: Session, data: LoginIn) -> tuple[User, str]:
    user = db.scalar(select(User).where(User.email == data.email))
    password_ok = verify_password(data.password, user.password_hash if user else None)
    # One message for every case, so that it does not reveal which emails have accounts.
    if user is None or not password_ok or not user.is_active:
        raise NotSignedIn("The email or password is incorrect.")
    token = _issue_refresh_token(db, user.id)
    db.commit()
    return user, token


def refresh(db: Session, token: str | None) -> tuple[User, str]:
    """Swap a refresh token for a new one. Each token works once."""
    user_id = None
    if token:
        user_id = db.scalar(
            update(RefreshToken)
            .where(
                RefreshToken.token_hash == hash_refresh_token(token),
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > func.now(),
            )
            .values(revoked_at=func.now())
            .returning(RefreshToken.user_id)
        )
    user = db.get(User, user_id) if user_id else None
    if user is None or not user.is_active:
        db.commit()
        raise NotSignedIn("Your session has ended. Sign in again.")
    new_token = _issue_refresh_token(db, user.id)
    db.commit()
    return user, new_token


def sign_out(db: Session, token: str | None) -> None:
    if token:
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.token_hash == hash_refresh_token(token), RefreshToken.revoked_at.is_(None))
            .values(revoked_at=func.now())
        )
        db.commit()


def _issue_refresh_token(db: Session, user_id: int) -> str:
    # Clear this user's finished tokens, so that the table does not grow forever.
    db.execute(
        delete(RefreshToken).where(
            RefreshToken.user_id == user_id,
            or_(RefreshToken.expires_at <= func.now(), RefreshToken.revoked_at.is_not(None)),
        )
    )
    token = new_refresh_token()
    expires_at = datetime.now(UTC) + timedelta(days=get_settings().refresh_token_days)
    db.add(RefreshToken(user_id=user_id, token_hash=hash_refresh_token(token), expires_at=expires_at))
    return token
