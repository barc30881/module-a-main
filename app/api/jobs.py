"""
Job Management Endpoints
Submit jobs for processing and check status
"""
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlmodel import Session, select
from typing import Dict, Any, Optional
import uuid
import json
from datetime import datetime
from app.core.database import get_session
from app.core.auth import get_current_user
from app.models.job import Job, JobStatus
from MLOps_Pipeline.config.mod56_schema import MOD56Input
from worker.tasks import process_mod56_to_mod80

router = APIRouter(prefix="/api/v1/jobs", tags=["jobs"])

@router.post("/mod80/submit", status_code=status.HTTP_202_ACCEPTED)
async def submit_mod80_job(
    mod56_input: MOD56Input,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Submit MOD56 data for MOD80 processing.
    Returns immediately with job_id (202 Accepted).
    Processing happens asynchronously via Celery worker.
    """
    job_id = f"job-{uuid.uuid4()}"
    
    # Create job record first
    job = Job(
        job_id=job_id,
        status=JobStatus.PENDING,
        input_data=mod56_input.model_dump_json(),
        user_id=current_user,
        data_window_start=mod56_input.timestamp,
        data_window_end=mod56_input.timestamp
    )
    
    # Queue the Celery task and capture task ID
    celery_task = process_mod56_to_mod80.delay(
        job_id=job_id,
        mod56_data=mod56_input.model_dump()
    )
    
    # Store Celery task ID for monitoring
    job.celery_task_id = celery_task.id
    
    # Save to database
    session.add(job)
    session.commit()
    return {
        "job_id": job_id,
        "status": "queued",
        "status_url": f"/api/v1/jobs/{job_id}/status",
        "created_at": job.created_at.isoformat()
    }

@router.get("/{job_id}/status")
async def get_job_status(
    job_id: str,
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user)
) -> Dict[str, Any]:
    """Check job processing status and retrieve results."""
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Job {job_id} not found")
    if job.user_id != current_user:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorized to access this job")
    response = {
        "job_id": job.job_id,
        "status": job.status,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat()
    }
    if job.status == JobStatus.COMPLETED:
        response["result"] = json.loads(job.result_data)
        response["completed_at"] = job.completed_at.isoformat()
    elif job.status == JobStatus.FAILED:
        response["error"] = job.error_message
    return response

@router.get("/")
async def list_jobs(
    session: Session = Depends(get_session),
    current_user: str = Depends(get_current_user),
    status: Optional[JobStatus] = None,
    limit: int = 100
) -> Dict[str, Any]:
    """List jobs for the current user."""
    query = select(Job).where(Job.user_id == current_user)
    if status:
        query = query.where(Job.status == status)
    query = query.order_by(Job.created_at.desc()).limit(limit)
    jobs = session.exec(query).all()
    return {
        "jobs": [
            {
                "job_id": job.job_id,
                "status": job.status,
                "created_at": job.created_at.isoformat()
            }
            for job in jobs
        ],
        "total": len(jobs)
    }
