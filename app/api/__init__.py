"""
API Package
Contains all API routes and endpoints.
"""
from .endpoints import router as endpoints_router
from .auth import router as auth_router
from .protected import router as protected_router
from .jobs import router as jobs_router

__all__ = ["endpoints_router", "auth_router", "protected_router", "jobs_router"]
    
