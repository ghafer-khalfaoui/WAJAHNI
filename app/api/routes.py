from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from google import genai

from app.core.database import get_db
from app.core.security import get_current_admin, require_registration_token, SecurityService
from app.core.config import settings
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.document import DocumentIngestRequest, DocumentIngestResponse
from app.schemas.admin import TenantRegisterRequest, TenantRegisterResponse
from app.models.university import University, AdminUser
from app.models.document import DocumentChunk
from app.services.tenants import TenantConflict, provision_tenant
from app.services.vector_store import VectorStoreService

router = APIRouter()
client = genai.Client(api_key=settings.GEMINI_API_KEY)

@router.post("/auth/register-tenant", response_model=TenantRegisterResponse, tags=["Authentication"],
             dependencies=[Depends(require_registration_token)])
async def register_new_tenant(request: TenantRegisterRequest, db: AsyncSession = Depends(get_db)):
    """
    Provisions a new university tenant and its primary admin. Closed unless TENANT_REGISTRATION_TOKEN is set
    and sent in the X-Registration-Token header (WJ-005).
    """
    try:
        university, admin = await provision_tenant(
            db, university_name=request.university_name, domain=request.domain,
            primary_color=request.primary_color, secondary_color=request.secondary_color,
            admin_username=request.admin_username, admin_email=request.admin_email,
            admin_password=request.admin_password)
    except TenantConflict as conflict:
        raise HTTPException(status_code=400, detail=str(conflict))
    return TenantRegisterResponse(
        university_id=university.id,
        admin_id=admin.id,
        message=f"Successfully provisioned institutional tenant for {request.university_name}."
    )

@router.post("/auth/login", tags=["Authentication"])
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    """
    Verifies user credentials against the database and issues a secure JWT token containing tenant constraints.
    """
    # Query database for the admin user
    result = await db.execute(select(AdminUser).filter_by(username=form_data.username))
    admin = result.scalars().first()
    
    # Secure verification step
    if not admin or not SecurityService.verify_password(form_data.password, admin.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # The JWT token now embeds the specific university_id to guarantee data isolation
    access_token = SecurityService.create_access_token(
        data={"sub": admin.username, "role": "admin", "university_id": admin.university_id}
    )
    
    return {"access_token": access_token, "token_type": "bearer"}

# ... Keep your existing /knowledge/ingest and /chat/ask routes operational below ...