"""Creating a university (tenant) is closed by default and needs a secret token (WJ-005).

Offline tests always run. Database tests need WAJAHNI_TEST_DB_URL and use a temporary schema.
"""
import os

import pytest
from pydantic import SecretStr

URL = os.environ.get("WAJAHNI_TEST_DB_URL")
needs_db = pytest.mark.skipif(not URL, reason="set WAJAHNI_TEST_DB_URL to run against a real database")

TOKEN = "unit-test-registration-token"
BODY = {
    "university_name": "Example U", "domain": "example.edu",
    "admin_username": "boss", "admin_email": "boss@example.edu", "admin_password": "a-long-test-password",
}


def set_token(monkeypatch, value: str) -> None:
    from app.core.config import settings

    monkeypatch.setattr(settings, "TENANT_REGISTRATION_TOKEN", SecretStr(value))


def register(client, token=None, **changes):
    headers = {} if token is None else {"X-Registration-Token": token}
    return client.post("/api/auth/register-tenant", json={**BODY, **changes}, headers=headers)


@pytest.fixture
def client_without_database():
    """Any use of the database fails the test: a refused request must never reach it."""
    from fastapi.testclient import TestClient

    from app.core.database import get_db
    from app.main import app

    class ForbiddenSession:
        def __getattr__(self, name):
            raise AssertionError(f"the database was used ({name}) before the token was accepted")

    async def forbidden_db():
        yield ForbiddenSession()

    app.dependency_overrides[get_db] = forbidden_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_registration_is_closed_when_no_token_is_configured(client_without_database, monkeypatch):
    set_token(monkeypatch, "")
    assert register(client_without_database).status_code == 403  # no header
    assert register(client_without_database, token="anything").status_code == 403
    assert register(client_without_database, token="").status_code == 403  # "" must not match an empty setting


@pytest.mark.parametrize("sent", [None, "", "wrong-token", TOKEN + "x", TOKEN[:-1]])
def test_a_missing_or_wrong_token_is_refused(client_without_database, monkeypatch, sent):
    set_token(monkeypatch, TOKEN)
    response = register(client_without_database, token=sent)
    assert response.status_code == 403
    assert TOKEN not in response.text  # the secret is never echoed back


def test_the_gate_accepts_exactly_the_configured_token(monkeypatch):
    from fastapi import HTTPException

    from app.core.security import require_registration_token

    set_token(monkeypatch, TOKEN)
    assert require_registration_token(TOKEN) is None
    with pytest.raises(HTTPException) as refused:
        require_registration_token("nope")
    assert refused.value.status_code == 403


@pytest.fixture
def client_with_database(monkeypatch):
    from fastapi.testclient import TestClient

    from app.core.database import get_db
    from app.main import app
    from db_helpers import db_override, scratch_schema

    set_token(monkeypatch, TOKEN)
    with scratch_schema(URL) as schema:
        app.dependency_overrides[get_db] = db_override(URL, schema)
        try:
            with TestClient(app) as client:
                yield client
        finally:
            app.dependency_overrides.pop(get_db, None)


@needs_db
def test_the_right_token_creates_a_tenant_whose_admin_can_log_in(client_with_database):
    created = register(client_with_database, token=TOKEN)
    assert created.status_code == 200 and created.json()["university_id"]
    login = client_with_database.post(
        "/api/auth/login", data={"username": "boss", "password": BODY["admin_password"]})
    assert login.status_code == 200 and login.json()["access_token"]


@needs_db
def test_domains_are_stored_in_lower_case_so_case_cannot_be_used_to_squat(client_with_database):
    assert register(client_with_database, token=TOKEN, domain="Example.EDU").status_code == 200
    again = register(client_with_database, token=TOKEN, domain="example.edu", university_name="Other U",
                     admin_username="other", admin_email="other@example.edu")
    assert again.status_code == 400 and "domain" in again.json()["detail"].lower()


@needs_db
@pytest.mark.parametrize("field,value", [
    ("university_name", "Example U"), ("admin_username", "boss"), ("admin_email", "boss@example.edu"),
])
def test_a_duplicate_is_a_clean_400_not_a_server_error(client_with_database, field, value):
    assert register(client_with_database, token=TOKEN).status_code == 200
    second = {"university_name": "Second U", "domain": "second.edu", "admin_username": "second",
              "admin_email": "second@second.edu", field: value}
    response = register(client_with_database, token=TOKEN, **second)
    assert response.status_code == 400
