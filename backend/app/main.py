"""FYP Desk API."""

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.core.deps import Db
from app.core.errors import AppError
from app.routers import auth, groups, milestones, projects, proposals, users
from app.schemas.common import ErrorOut

app = FastAPI(
    title="FYP Desk API",
    version="1.0.0",
    description=(
        "Manages final year projects from group formation to marks.\n\n"
        "**To try protected endpoints:** call `POST /api/auth/login`, copy `access_token`, "
        "press **Authorize** and paste it."
    ),
    docs_url="/api/docs",
    redoc_url=None,
    openapi_url="/api/openapi.json",
)

api = APIRouter(
    prefix="/api",
    responses={
        401: {"model": ErrorOut, "description": "Not signed in"},
        403: {"model": ErrorOut, "description": "Signed in, but not allowed"},
        404: {"model": ErrorOut, "description": "Not found"},
        409: {"model": ErrorOut, "description": "Breaks a rule, such as a full group"},
    },
)
for module in (auth, users, groups, proposals, milestones, projects):
    api.include_router(module.router)


@api.get("/health", tags=["Health"], responses={401: {}, 403: {}})
def health(db: Db) -> dict[str, str]:
    """Used by Docker and the hosting platform to check that the API can reach the database."""
    db.execute(text("SELECT 1"))
    return {"status": "ok"}


app.include_router(api)


@app.exception_handler(AppError)
def handle_app_error(_: Request, error: AppError) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if error.status_code == 401 else None
    return JSONResponse({"detail": error.message}, error.status_code, headers)
