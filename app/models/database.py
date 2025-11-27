"""
Database Models
SQLModel definitions for database tables.
"""
from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime

class PredictionRecord(SQLModel, table=True):
    """Database model for storing prediction records."""
    id: Optional[int] = Field(default=None, primary_key=True)
    input_data: str  # JSON string of input data
    prediction_result: str  # JSON string of prediction result
    model_version: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

class APILog(SQLModel, table=True):
    """Database model for API request logging."""
    id: Optional[int] = Field(default=None, primary_key=True)
    endpoint: str
    method: str
    status_code: int
    response_time: float  # in seconds
    created_at: datetime = Field(default_factory=datetime.utcnow)
