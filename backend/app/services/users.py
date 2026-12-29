"""Accounts managed by the coordinator."""

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import Conflict, NotFound
from app.core.security import hash_password
from app.models import RefreshToken, RequestStatus, Role, SupervisionRequest, SupervisorProfile, User
from app.schemas.user import SupervisorIn, SupervisorOut


def accepted_groups(db: Session, supervisor_id: int) -> int:
    return db.scalar(
        select(func.count()).where(
            SupervisionRequest.supervisor_id == supervisor_id,
            SupervisionRequest.status == RequestStatus.ACCEPTED,
        )
    )


def list_supervisors(db: Session) -> list[SupervisorOut]:
    accepted = (
        select(func.count())
        .where(
            SupervisionRequest.supervisor_id == SupervisorProfile.user_id,
            SupervisionRequest.status == RequestStatus.ACCEPTED,
        )
        .correlate(SupervisorProfile)
        .scalar_subquery()
    )
    rows = db.execute(
        select(User, SupervisorProfile, accepted)
        .join(SupervisorProfile)
        .where(User.is_active)
        .order_by(User.full_name)
    )
    return [_supervisor_out(user, profile, count) for user, profile, count in rows]


def create_supervisor(db: Session, data: SupervisorIn) -> SupervisorOut:
    user = User(
        full_name=data.full_name,
        email=data.email,
        password_hash=hash_password(data.password),
        role=Role.SUPERVISOR,
        supervisor=SupervisorProfile(department=data.department, max_groups=data.max_groups),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise Conflict("An account with this email already exists.") from error
    return _supervisor_out(user, user.supervisor, 0)


def set_supervisor_limit(db: Session, supervisor_id: int, max_groups: int) -> SupervisorOut:
    # The same row lock is taken when a request is accepted, so the two cannot cross.
    profile = db.get(SupervisorProfile, supervisor_id, with_for_update=True)
    if profile is None:
        raise NotFound("Supervisor not found.")
    current = accepted_groups(db, supervisor_id)
    if max_groups < current:
        raise Conflict(f"This supervisor already has {current} groups, so the limit cannot be lower.")
    profile.max_groups = max_groups
    db.commit()
    return _supervisor_out(profile.user, profile, current)


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.role, User.full_name)))


def set_active(db: Session, user_id: int, is_active: bool, acting_user: User) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFound("User not found.")
    if user.id == acting_user.id:
        raise Conflict("You cannot deactivate your own account.")
    user.is_active = is_active
    if not is_active:
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=func.now())
        )
    db.commit()
    return user


def _supervisor_out(user: User, profile: SupervisorProfile, current: int) -> SupervisorOut:
    return SupervisorOut(
        id=user.id,
        full_name=user.full_name,
        department=profile.department,
        max_groups=profile.max_groups,
        current_groups=current,
    )
