"""
Job Tracking Database Models
"""
from sqlmodel import SQLModel, Field, Column, Index
from sqlalchemy import DateTime
from sqlalchemy.sql import func
from typing import Optional
from datetime import datetime, timezone
from enum import Enum


class JobStatus(str, Enum):
    """Job processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Job(SQLModel, table=True):
    """Job tracking table"""
    __tablename__ = "jobs"
    
    job_id: str = Field(primary_key=True)
    status: JobStatus = Field(default=JobStatus.PENDING, index=True)
    celery_task_id: Optional[str] = Field(default=None, index=True)  # Celery task ID for monitoring
    input_data: str = Field()  # JSON string of MOD56 input
    result_data: Optional[str] = Field(default=None)  # JSON string of MOD80 output
    error_message: Optional[str] = Field(default=None)
    
    # Metadata
    feature_set_hash: Optional[str] = Field(default=None, index=True)
    data_window_start: Optional[datetime] = Field(default=None)
    data_window_end: Optional[datetime] = Field(default=None)
    
    # Timestamps
    created_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), default=func.now())
    )
    updated_at: datetime = Field(
        sa_column=Column(DateTime(timezone=True), default=func.now(), onupdate=func.now())
    )
    completed_at: Optional[datetime] = Field(default=None)
    
    # User tracking
    user_id: Optional[str] = Field(default=None, index=True)
    
    # Composite indexes for common query patterns
    __table_args__ = (
        Index('ix_user_status', 'user_id', 'status'),
        Index('ix_created_at', 'created_at'),
    )
    
    def mark_processing(self) -> None:
        """Mark job as processing"""
        self.status = JobStatus.PROCESSING
        self.updated_at = datetime.now(timezone.utc)
    
    def mark_completed(self, result: str) -> None:
        """Mark job as completed with result data"""
        self.status = JobStatus.COMPLETED
        self.result_data = result
        self.completed_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)
        self.error_message = None
    
    def mark_failed(self, error: str) -> None:
        """Mark job as failed with error message"""
        self.status = JobStatus.FAILED
        self.error_message = error
        self.completed_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)
