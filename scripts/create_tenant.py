r"""Create a university (tenant) and its first admin, from your own machine. Needs a running database.

    .\.venv\Scripts\python.exe -m scripts.create_tenant --name "Example University" --domain example.edu ^
        --admin-username boss --admin-email boss@example.edu

The password is asked twice at the prompt (hidden). It is never a command-line argument, because
arguments end up in shell history. This is the safe replacement for the open web endpoint (WJ-005).
"""
import argparse
import asyncio
import getpass
import sys

from app.core.database import AsyncSessionLocal
from app.services.tenants import TenantConflict, provision_tenant

MIN_PASSWORD_LENGTH = 12


def read_new_password(ask=getpass.getpass) -> str:
    password = ask("Admin password (hidden): ")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(f"The password must have at least {MIN_PASSWORD_LENGTH} characters.")
    if ask("Repeat the password: ") != password:
        raise ValueError("The two passwords do not match.")
    return password


def main(argv=None, read_password=read_new_password, session_factory=AsyncSessionLocal) -> int:
    parser = argparse.ArgumentParser(description="Create a university and its first admin.")
    parser.add_argument("--name", required=True, help="University name")
    parser.add_argument("--domain", required=True, help="e.g. gju.edu.jo (stored in lower case)")
    parser.add_argument("--admin-username", required=True)
    parser.add_argument("--admin-email", required=True)
    args = parser.parse_args(argv)
    try:
        password = read_password()
    except ValueError as problem:
        print(problem, file=sys.stderr)
        return 2

    async def create() -> int:
        async with session_factory() as db:
            try:
                university, admin = await provision_tenant(
                    db, university_name=args.name, domain=args.domain, admin_username=args.admin_username,
                    admin_email=args.admin_email, admin_password=password)
            except TenantConflict as conflict:
                print(conflict, file=sys.stderr)
                return 1
            print(f"Created university id={university.id} domain={university.domain} "
                  f"with admin '{admin.username}' (id={admin.id}).")
            return 0

    return asyncio.run(create())


if __name__ == "__main__":
    sys.exit(main())
