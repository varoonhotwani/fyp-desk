from fastapi import APIRouter, status

from app.core.deps import Coordinator, CurrentUser, Db
from app.schemas.user import ActiveIn, SupervisorIn, SupervisorLimitIn, SupervisorOut, UserOut
from app.services import users

router = APIRouter(tags=["Users"])


@router.get("/supervisors")
def list_supervisors(db: Db, _: CurrentUser) -> list[SupervisorOut]:
    """Active supervisors, with their group limit and how many groups they have."""
    return users.list_supervisors(db)


@router.post("/supervisors", status_code=status.HTTP_201_CREATED)
def create_supervisor(data: SupervisorIn, db: Db, _: Coordinator) -> SupervisorOut:
    return users.create_supervisor(db, data)


@router.patch("/supervisors/{supervisor_id}")
def set_supervisor_limit(supervisor_id: int, data: SupervisorLimitIn, db: Db, _: Coordinator) -> SupervisorOut:
    return users.set_supervisor_limit(db, supervisor_id, data.max_groups)


@router.get("/users", response_model=list[UserOut])
def list_users(db: Db, _: Coordinator):
    return users.list_users(db)


@router.patch("/users/{user_id}/active", response_model=UserOut)
def set_active(user_id: int, data: ActiveIn, db: Db, coordinator: Coordinator):
    """Deactivate or reactivate an account. A deactivated user is signed out at once."""
    return users.set_active(db, user_id, data.is_active, coordinator)
