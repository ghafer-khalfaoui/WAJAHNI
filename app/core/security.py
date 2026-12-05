import hmac
import os
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, Header, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from passlib.context import CryptContext
from app.core.config import settings

# Setup password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

# Signing configuration comes only from validated settings (fail-fast at boot).
# There is intentionally no hard-coded fallback secret.
SECRET_KEY = settings.JWT_SECRET_KEY
ALGORITHM = settings.JWT_ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = settings.ACCESS_TOKEN_EXPIRE_MINUTES

class SecurityService:
    @staticmethod
    def hash_password(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        to_encode = data.copy()
        expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

# Dependency to protect routes
async def get_current_admin(token: str = Depends(oauth2_scheme)) -> dict:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        admin_id: str = payload.get("sub")
        role: str = payload.get("role")
        
        if admin_id is None or role != "admin":
            raise credentials_exception
            
        return {"admin_id": admin_id, "role": role, "university_id": payload.get("university_id")}
    except jwt.PyJWTError:
        raise credentials_exception


def require_registration_token(x_registration_token: Optional[str] = Header(default=None)) -> None:
    """Gate for creating a university: the X-Registration-Token header must equal the configured secret.

    An empty setting means "closed", so an empty header never matches it. The comparison is constant-time,
    and the answer is the same whether the endpoint is closed or the token is wrong.
    """
    configured = settings.TENANT_REGISTRATION_TOKEN.get_secret_value()
    sent = x_registration_token or ""
    if not configured or not hmac.compare_digest(sent.encode("utf-8"), configured.encode("utf-8")):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Tenant registration is not available.")
