"""
JWT Authentication Module
Implements Bearer token authentication for all API endpoints

Security Features:
- Explicit algorithm validation (prevents "none" algorithm attack)
- Required claims validation (sub, exp, iat)
- Signature verification enforced
- Expiration time verification enforced
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt  # ✅ PyJWT v2
from jwt.exceptions import InvalidTokenError  # ✅ PyJWT 2.x uses InvalidTokenError
from passlib.context import CryptContext
from pydantic import BaseModel
from app.core.config import settings

# Security Configuration
# ✅ CRITICAL: Explicit algorithm allowlist to prevent algorithm confusion attacks
ALLOWED_ALGORITHMS = ["HS256"]

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Bearer token scheme
security = HTTPBearer()

# Token models
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    user_id: Optional[str] = None

# Password utilities
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Generate password hash."""
    return pwd_context.hash(password)

# JWT utilities
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create JWT access token with secure defaults.
    
    Args:
        data: Token payload (must contain 'sub' claim for user ID)
        expires_delta: Optional expiration time delta
    
    Returns:
        Encoded JWT token string
    
    Security:
        - Uses HS256 algorithm (explicit, no algorithm confusion)
        - Adds iat (issued at) timestamp
        - Adds exp (expiration) timestamp
    """
    to_encode = data.copy()
    now = datetime.now(timezone.utc)
    
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(hours=24)
    
    to_encode.update({
        "exp": expire,
        "iat": now  # ✅ Add issued-at timestamp for better security
    })
    
    # ✅ Use explicit algorithm (prevents algorithm confusion attacks)
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALLOWED_ALGORITHMS[0])
    return encoded_jwt

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> TokenData:
    """
    Verify JWT token and return token data.
    
    Security Features:
    - ✅ Explicit algorithm validation (prevents algorithm confusion)
    - ✅ Signature verification enforced
    - ✅ Expiration verification enforced
    - ✅ Issued-at verification enforced
    - ✅ Required claims validation (exp, iat, sub)
    
    Raises:
        HTTPException: If token is invalid, expired, or missing required claims
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        token = credentials.credentials
        
        # ✅ CRITICAL: Decode with explicit security options
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=ALLOWED_ALGORITHMS,  # ✅ Only allow HS256
            options={
                "verify_signature": True,    # ✅ Enforce signature verification
                "verify_exp": True,          # ✅ Enforce expiration verification
                "verify_iat": True,          # ✅ Enforce issued-at verification
                "require": ["exp", "iat", "sub"]  # ✅ Require critical claims
            }
        )
        
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
        
        token_data = TokenData(user_id=user_id)
    except InvalidTokenError:
        raise credentials_exception
    
    return token_data

# Dependency for protected endpoints
def get_current_user(token_data: TokenData = Depends(verify_token)) -> str:
    """
    Get current authenticated user ID.
    Use as dependency in protected endpoints.
    """
    return token_data.user_id