"""
Pydantic Schemas
Data validation schemas for API requests and responses.
"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class HealthResponse(BaseModel):
    """Health check response schema."""
    status: str
    service: str
    timestamp: datetime

class PredictionRequest(BaseModel):
    """Prediction request schema."""
    data: List[float]
    features: List[str]

class PredictionResponse(BaseModel):
    """Prediction response schema."""
    prediction: List[float]
    confidence: Optional[float] = None
    model_version: str

class APIResponse(BaseModel):
    """Standard API response schema."""
    success: bool
    message: str
    data: Optional[dict] = None


# Job Processing Schemas
class JobSubmitRequest(BaseModel):
    """MOD56 job submission request."""
    mod_name: str
    products: List[dict]
    metadata: Optional[dict] = None


class JobResponse(BaseModel):
    """Job status response."""
    job_id: str
    status: str  # pending, processing, completed, failed, queued
    message: Optional[str] = None
    result: Optional[str] = None  # JSON string of MOD80 output
    error: Optional[str] = None


class JobListResponse(BaseModel):
    """List of jobs response."""
    jobs: List[dict]
    total: int
    limit: int
    offset: int
