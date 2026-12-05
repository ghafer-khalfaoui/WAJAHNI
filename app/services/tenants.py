"""Create a university (tenant) and its first admin. Used by the API route and `scripts/create_tenant.py`."""
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import SecurityService
from app.models.university import AdminUser, University


class TenantConflict(Exception):
    """Something that must be unique is already taken. The message is safe to show to the caller."""


async def provision_tenant(
    db: AsyncSession, *, university_name: str, domain: str, admin_username: str, admin_email: str,
    admin_password: str, primary_color: str = "#003366", secondary_color: str = "#e6f2ff",
) -> tuple[University, AdminUser]:
    domain = domain.strip().lower()  # "GJU.edu.jo" and "gju.edu.jo" must be the same university
    checks = [
        (University, func.lower(University.domain), domain, "A university with this domain already exists."),
        (University, func.lower(University.name), university_name.strip().lower(),
         "A university with this name already exists."),
        (AdminUser, AdminUser.username, admin_username, "Username is already taken."),
        (AdminUser, func.lower(AdminUser.email), admin_email.strip().lower(), "Email is already used."),
    ]
    for model, column, value, message in checks:
        if (await db.execute(select(model.id).where(column == value))).first():
            raise TenantConflict(message)

    university = University(name=university_name.strip(), domain=domain,
                            primary_color=primary_color, secondary_color=secondary_color)
    db.add(university)
    await db.flush()  # the new id is needed for the admin
    admin = AdminUser(university_id=university.id, username=admin_username, email=admin_email.strip(),
                      hashed_password=SecurityService.hash_password(admin_password))
    db.add(admin)
    await db.commit()
    return university, admin
