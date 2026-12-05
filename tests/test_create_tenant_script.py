"""scripts/create_tenant.py: the local way to create a university (WJ-005). Password is never an argument."""
import os

import pytest

URL = os.environ.get("WAJAHNI_TEST_DB_URL")
needs_db = pytest.mark.skipif(not URL, reason="set WAJAHNI_TEST_DB_URL to run against a real database")
ARGS = ["--name", "Example U", "--domain", "Example.edu", "--admin-username", "boss",
        "--admin-email", "boss@example.edu"]
PASSWORD = "a-long-test-password"


def test_short_passwords_are_refused():
    from scripts.create_tenant import read_new_password

    with pytest.raises(ValueError, match="at least 12"):
        read_new_password(ask=lambda prompt: "short")


def test_two_different_entries_are_refused():
    from scripts.create_tenant import read_new_password

    answers = iter([PASSWORD, PASSWORD + "x"])
    with pytest.raises(ValueError, match="do not match"):
        read_new_password(ask=lambda prompt: next(answers))


def test_two_equal_entries_are_accepted():
    from scripts.create_tenant import read_new_password

    assert read_new_password(ask=lambda prompt: PASSWORD) == PASSWORD


def test_the_password_cannot_be_given_on_the_command_line(capsys):
    from scripts.create_tenant import main

    with pytest.raises(SystemExit):
        main(ARGS + ["--admin-password", PASSWORD])  # would end up in shell history
    assert "unrecognized arguments" in capsys.readouterr().err


@needs_db
def test_creates_the_university_and_refuses_a_second_run(capsys):
    from sqlalchemy import select
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from sqlalchemy.pool import NullPool

    from app.models.university import AdminUser, University
    from db_helpers import run_in_schema, scratch_schema
    from scripts.create_tenant import main

    with scratch_schema(URL) as schema:
        def factory():  # called inside the script's own event loop; NullPool leaves no open sockets behind
            engine = create_async_engine(URL, poolclass=NullPool,
                                         connect_args={"server_settings": {"search_path": schema}})
            return async_sessionmaker(engine, expire_on_commit=False)()

        assert main(ARGS, read_password=lambda: PASSWORD, session_factory=factory) == 0
        out = capsys.readouterr().out
        assert "example.edu" in out and PASSWORD not in out
        assert main(ARGS, read_password=lambda: PASSWORD, session_factory=factory) == 1
        assert "already exists" in capsys.readouterr().err

        async def look(db):
            domains = (await db.execute(select(University.domain))).scalars().all()
            admins = (await db.execute(select(AdminUser.username))).scalars().all()
            return domains, admins

        assert run_in_schema(URL, schema, look) == (["example.edu"], ["boss"])
