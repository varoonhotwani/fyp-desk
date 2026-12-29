import re
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from conftest import PASSWORD
from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.main import app
from app.models import RefreshToken, User


def test_passwords_and_refresh_tokens_are_stored_as_hashes(new_student):
    student = new_student()
    with SessionLocal() as db:
        assert db.get(User, student.id).password_hash.startswith("$argon2id$")
        stored = db.scalar(select(RefreshToken.token_hash))
    assert stored != student.http.cookies["refresh_token"]


@pytest.mark.parametrize(
    "email, password", [("student1@example.com", "wrong password"), ("nobody@example.com", PASSWORD)]
)
def test_wrong_email_and_wrong_password_get_the_same_answer(http, new_student, email, password):
    new_student()
    response = http.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 401
    assert response.json()["detail"] == "The email or password is incorrect."


def test_email_is_not_case_sensitive(http, new_student):
    new_student()
    response = http.post("/api/auth/login", json={"email": "Student1@Example.com", "password": PASSWORD})
    assert response.status_code == 200


def test_duplicate_email_or_student_number_is_refused(http, new_student):
    new_student()
    body = {
        "full_name": "Copy",
        "email": "STUDENT1@example.com",
        "password": PASSWORD,
        "student_no": "69999",
        "program": "BS CS",
    }
    assert http.post("/api/auth/register", json=body).status_code == 409
    body |= {"email": "new@example.com", "student_no": "60001"}
    assert http.post("/api/auth/register", json=body).status_code == 409


def test_registration_cannot_choose_a_role(http):
    body = {
        "full_name": "Sneaky",
        "email": "sneaky@example.com",
        "password": PASSWORD,
        "student_no": "61111",
        "program": "BS CS",
        "role": "coordinator",
    }
    assert http.post("/api/auth/register", json=body).json()["role"] == "student"


def test_registration_checks_its_input(http):
    body = {"full_name": " ", "email": "not-an-email", "password": "short", "student_no": "abc", "program": "x"}
    response = http.post("/api/auth/register", json=body)
    assert response.status_code == 422
    fields = {error["loc"][-1] for error in response.json()["detail"]}
    assert fields == {"full_name", "email", "password", "student_no", "program"}


def test_refresh_token_works_only_once(http, new_student):
    student = new_student()
    old = student.http.cookies["refresh_token"]
    assert student.http.post("/api/auth/refresh").status_code == 200
    assert student.http.cookies["refresh_token"] != old
    http.cookies.set("refresh_token", old)
    assert http.post("/api/auth/refresh").status_code == 401


def test_refresh_cookie_is_protected(http, new_student):
    new_student()
    response = http.post("/api/auth/login", json={"email": "student1@example.com", "password": PASSWORD})
    cookie = response.headers["set-cookie"]
    assert "HttpOnly" in cookie and "SameSite=strict" in cookie and "Path=/api/auth" in cookie


def test_signing_out_cancels_the_refresh_token(http, new_student):
    student = new_student()
    token = student.http.cookies["refresh_token"]
    student.post("/auth/logout", 204)
    http.cookies.set("refresh_token", token)
    assert http.post("/api/auth/refresh").status_code == 401


def test_expired_and_forged_tokens_are_refused(http, new_student):
    student = new_student()
    past = datetime.now(UTC) - timedelta(minutes=1)
    future = datetime.now(UTC) + timedelta(minutes=5)
    secret = get_settings().jwt_secret
    tokens = [
        jwt.encode({"sub": str(student.id), "exp": past}, secret, "HS256"),
        jwt.encode({"sub": str(student.id), "exp": future}, "x" * 40, "HS256"),
        jwt.encode({"sub": str(student.id), "exp": future}, None, "none"),
        jwt.encode({"sub": str(student.id)}, secret, "HS256"),
    ]
    for token in tokens:
        assert http.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_deactivated_user_loses_access_at_once(coordinator, new_student):
    student = new_student()
    coordinator.call("PATCH", f"/users/{student.id}/active", 200, is_active=False)
    student.get("/auth/me", 401)
    assert student.http.post("/api/auth/refresh").status_code == 401


def test_coordinator_cannot_lock_themselves_out(coordinator):
    coordinator.call("PATCH", f"/users/{coordinator.id}/active", 409, is_active=False)


PUBLIC = {
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/refresh"),
    ("POST", "/api/auth/logout"),
    ("GET", "/api/health"),
}


def test_every_other_endpoint_needs_sign_in(http):
    """Reads the endpoints from the OpenAPI document, so a new one cannot be forgotten."""
    checked = 0
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            if (method.upper(), path) in PUBLIC:
                continue
            url = re.sub(r"\{\w+\}", "1", path)
            assert http.request(method, url).status_code == 401, f"{method} {path}"
            checked += 1
    assert checked >= 25
