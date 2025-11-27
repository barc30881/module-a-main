"""
Example protected endpoints
"""
from fastapi import APIRouter, Depends
from app.core.auth import get_current_user

router = APIRouter(prefix="/protected", tags=["protected"])

@router.get("/me")
async def get_me(current_user_id: str = Depends(get_current_user)):
    """
    Example protected endpoint - requires valid JWT token.
    Returns the authenticated user's ID.
    """
    return {
        "user_id": current_user_id,
        "message": "Authentication successful!"
    }