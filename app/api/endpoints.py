"""
API Endpoints
Main API endpoints for the Module A application.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any
from app.core.auth import get_current_user
from app.core.config import settings

router = APIRouter(tags=["api"])

@router.get("/test")
async def test_endpoint(current_user: str = Depends(get_current_user)):
    """
    Test endpoint - requires authentication.
    Returns user ID of authenticated user.
    """
    return {
        "message": "API endpoint working correctly",
        "user_id": current_user
    }

@router.get("/info")
async def api_info(current_user: str = Depends(get_current_user)):
    """
    Get API information - requires authentication.
    """
    return {
        "name": "Module A API",
        "version": "1.0.0",
        "status": "operational",
        "authenticated_user": current_user
    }

@router.get("/health/vertex-ai")
async def vertex_ai_health_check(current_user: str = Depends(get_current_user)) -> Dict[str, Any]:
    """
    Check Vertex AI endpoint health status.
    
    Returns detailed health information including:
    - Endpoint availability
    - Model version
    - Circuit breaker state
    - Rate limiter status
    
    Requires authentication.
    """
    if not settings.VERTEX_AI_ENDPOINT_ID:
        return {
            "healthy": False,
            "error": "Vertex AI not configured",
            "message": "VERTEX_AI_ENDPOINT_ID is not set"
        }
    
    try:
        from app.services.vertex_ai import VertexAIService
        
        # Initialize service
        vertex_ai = VertexAIService(
            project_id=settings.GCP_PROJECT_ID,
            location=settings.GCP_LOCATION,
            credentials_path=settings.GCP_CREDENTIALS_PATH,
            max_requests_per_hour=settings.VERTEX_AI_MAX_REQUESTS_PER_HOUR,
            max_instances_per_request=settings.VERTEX_AI_MAX_INSTANCES_PER_REQUEST,
            circuit_breaker_threshold=settings.VERTEX_AI_CIRCUIT_BREAKER_THRESHOLD,
            circuit_breaker_timeout=settings.VERTEX_AI_CIRCUIT_BREAKER_TIMEOUT
        )
        
        # Perform health check
        health_status = vertex_ai.health_check()
        
        return {
            **health_status,
            "checked_by": current_user,
            "endpoint_configured": settings.VERTEX_AI_ENDPOINT_ID
        }
        
    except Exception as e:
        return {
            "healthy": False,
            "error": str(e),
            "error_type": type(e).__name__,
            "message": "Failed to perform health check"
        }
