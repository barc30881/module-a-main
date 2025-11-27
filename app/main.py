"""
FastAPI Application Entry Point
Main application file that initializes and runs the FastAPI server.
"""
from fastapi import FastAPI
from app.core.config import settings
from app.api import auth_router, protected_router, endpoints_router, jobs_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Module A - FastAPI Application with Vertex AI Integration",
    version="1.0.0"
)

# Include API routes
app.include_router(auth_router, prefix="/api/v1")
app.include_router(protected_router, prefix="/api/v1")
app.include_router(endpoints_router, prefix="/api/v1")
app.include_router(jobs_router)  # Already has /api/v1/jobs prefix

@app.get("/")
async def root():
    """Root endpoint providing basic information."""
    return {
        "message": "Module A API is running!",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring."""
    return {"status": "healthy", "service": "module-a"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
