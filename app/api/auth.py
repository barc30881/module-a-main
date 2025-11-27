"""
Authentication Endpoints
"""
import os
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from app.core.auth import (
    create_access_token,
    verify_password,
    get_password_hash,
    Token
)

router = APIRouter(prefix="/auth", tags=["authentication"])

# Request/Response models
class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    full_name: str

# TEMPORARY: In-memory user storage (replace with database in Week 2)
# Use lazy initialization to avoid bcrypt at import time
_fake_users_db = None

def get_fake_users_db():
    """Get or initialize fake users database"""
    global _fake_users_db
    if _fake_users_db is None:
        _fake_users_db = {
            "admin@module-a.com": {
                "email": "admin@module-a.com",
                "full_name": "Admin User",
                "hashed_password": get_password_hash("admin123"), # Change in production
                "user_id": "user-001"
            }
        }
    return _fake_users_db

@router.post("/login", response_model=Token)
async def login(credentials: LoginRequest):
    """
    Login endpoint - returns JWT access token.
    Default credentials:
    - Email: admin@module-a.com
    - Password: admin123
    """
    fake_users_db = get_fake_users_db()
    user = fake_users_db.get(credentials.email)
    if not user or not verify_password(credentials.password, user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user["user_id"]},
        expires_delta=timedelta(hours=24)
    )
    return Token(access_token=access_token, token_type="bearer")

@router.post("/register", response_model=Token)
async def register(user_data: RegisterRequest):
    """
    Register new user endpoint.
    TODO: Replace with real database in Week 2.
    """
    fake_users_db = get_fake_users_db()
    if user_data.email in fake_users_db:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    user_id = f"user-{len(fake_users_db) + 1:03d}"
    fake_users_db[user_data.email] = {
        "email": user_data.email,
        "full_name": user_data.full_name,
        "hashed_password": get_password_hash(user_data.password),
        "user_id": user_id
    }
    
    access_token = create_access_token(
        data={"sub": user_id},
        expires_delta=timedelta(hours=24)
    )
    return Token(access_token=access_token, token_type="bearer")