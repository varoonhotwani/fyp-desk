"""Tests run against a real PostgreSQL database, because the rules use its constraints and locks."""

import os
from datetime import UTC, datetime, timedelta

import pytest

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql://fypdesk:fypdesk@localhost:5432/fypdesk_test"
)
os.environ["JWT_SECRET"] = "a-secret-used-only-by-the-automated-tests"
os.environ["COOKIE_SECURE"] = "false"

from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from alembic import command  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role, User  # noqa: E402

PASSWORD = "correct horse battery"
PASSWORD_HASH = hash_password(PASSWORD)
ABSTRACT = "This project solves a real problem for students and it is described here in enough detail."


@pytest.fixture(scope="session", autouse=True)
def tables():
    with engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def empty_tables(tables):
    names = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


class Person:
    """A signed-in user with their own browser session."""

    def __init__(self, email: str) -> None:
        self.http = TestClient(app)
        response = self.http.post("/api/auth/login", json={"email": email, "password": PASSWORD})
        assert response.status_code == 200, response.text
        self.id = response.json()["user"]["id"]
        self.http.headers["Authorization"] = f"Bearer {response.json()['access_token']}"

    def call(self, method: str, path: str, expect: int, **json):
        response = self.http.request(method, f"/api{path}", json=json or None)
        assert response.status_code == expect, f"{method} {path}: {response.status_code} {response.text}"
        return response.json() if response.content else None

    def get(self, path: str, expect: int = 200):
        return self.call("GET", path, expect)

    def post(self, path: str, expect: int = 201, **json):
        return self.call("POST", path, expect, **json)


@pytest.fixture
def http():
    return TestClient(app)


@pytest.fixture
def coordinator():
    with SessionLocal() as db:
        db.add(
            User(
                full_name="Coordinator",
                email="coordinator@example.com",
                password_hash=PASSWORD_HASH,
                role=Role.COORDINATOR,
            )
        )
        db.commit()
    return Person("coordinator@example.com")


@pytest.fixture
def new_student(http):
    count = 0

    def create() -> Person:
        nonlocal count
        count += 1
        response = http.post(
            "/api/auth/register",
            json={
                "full_name": f"Student {count}",
                "email": f"student{count}@example.com",
                "password": PASSWORD,
                "student_no": str(60000 + count),
                "program": "BS Computer Science",
            },
        )
        assert response.status_code == 201, response.text
        person = Person(f"student{count}@example.com")
        person.student_no = str(60000 + count)
        return person

    return create


@pytest.fixture
def new_supervisor(coordinator):
    count = 0

    def create(max_groups: int = 5) -> Person:
        nonlocal count
        count += 1
        email = f"supervisor{count}@example.com"
        coordinator.post(
            "/supervisors",
            full_name=f"Supervisor {count}",
            email=email,
            password=PASSWORD,
            department="Computer Science",
            max_groups=max_groups,
        )
        return Person(email)

    return create


@pytest.fixture
def new_group(new_student):
    """A group with one student. It gets a supervisor if one is passed."""
    count = 0

    def create(supervisor: Person | None = None) -> tuple[int, Person]:
        nonlocal count
        count += 1
        leader = new_student()
        group_id = leader.post("/groups", name=f"Group {count}")["id"]
        if supervisor:
            request = ask(leader, group_id, supervisor)
            supervisor.post(f"/supervision-requests/{request['id']}/accept", 200)
        return group_id, leader

    return create


def ask(leader: Person, group_id: int, supervisor: Person, expect: int = 201):
    return leader.post(
        f"/groups/{group_id}/supervision-requests",
        expect,
        supervisor_id=supervisor.id,
        message="Please supervise our project.",
    )


def draft(leader: Person, group_id: int, expect: int = 201, title: str = "A useful project title"):
    return leader.post(f"/groups/{group_id}/proposals", expect, title=title, abstract=ABSTRACT)


def add_milestone(coordinator: Person, days: int = 7, max_marks: int = 10):
    return coordinator.post(
        "/milestones",
        title="Design document",
        description="ER diagram and screens.",
        due_at=(datetime.now(UTC) + timedelta(days=days)).isoformat(),
        max_marks=max_marks,
    )
