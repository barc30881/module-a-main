"""Celery application configuration"""
from celery import Celery
from celery.schedules import crontab
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

app = Celery('module-a')

# Get broker and result backend URLs with proper defaults
broker_url = getattr(settings, 'CELERY_BROKER_URL', None) or 'redis://localhost:6379/0'
result_backend = getattr(settings, 'CELERY_RESULT_BACKEND', None) or 'redis://localhost:6379/0'

app.conf.update(
    broker_url=broker_url,
    result_backend=result_backend,
    task_serializer='json',
    result_serializer='json',
    accept_content=['json'],
    timezone='UTC',
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 1 hour hard limit
    task_soft_time_limit=3000,  # 50 minutes soft limit
)

app.autodiscover_tasks(['worker'])


@app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """
    Setup periodic health checks for Vertex AI.
    Only runs if Vertex AI is configured.
    """
    if settings.VERTEX_AI_ENDPOINT_ID:
        # Health check every 5 minutes
        sender.add_periodic_task(
            300.0,  # 5 minutes
            check_vertex_ai_health.s(),
            name='vertex-ai-health-check-periodic'
        )
        logger.info("Scheduled periodic Vertex AI health checks")


@app.task(name='worker.tasks.check_vertex_ai_health')
def check_vertex_ai_health():
    """
    Periodic health check for Vertex AI endpoint.
    Logs health status and can trigger alerts if unhealthy.
    """
    from app.services.vertex_ai import VertexAIService
    
    if not settings.VERTEX_AI_ENDPOINT_ID:
        logger.info("Vertex AI health check skipped - no endpoint configured")
        return {"status": "disabled", "reason": "no_endpoint_configured"}
    
    try:
        vertex_ai = VertexAIService(
            project_id=settings.GCP_PROJECT_ID,
            location=settings.GCP_LOCATION,
            credentials_path=settings.GCP_CREDENTIALS_PATH,
            max_requests_per_hour=settings.VERTEX_AI_MAX_REQUESTS_PER_HOUR,
            max_instances_per_request=settings.VERTEX_AI_MAX_INSTANCES_PER_REQUEST
        )
        
        health_status = vertex_ai.health_check()
        
        if health_status["healthy"]:
            logger.info(f"Vertex AI health check passed: {health_status}")
        else:
            logger.error(
                f"Vertex AI health check FAILED: {health_status}",
                extra={"health_status": health_status, "alert": True}
            )
            # TODO: Send alert to monitoring system (PagerDuty, Slack, etc.)
        
        return health_status
        
    except Exception as e:
        logger.error(
            f"Vertex AI health check exception: {e}",
            extra={"error": str(e), "error_type": type(e).__name__, "alert": True},
            exc_info=True
        )
        return {
            "healthy": False,
            "error": str(e),
            "error_type": type(e).__name__
        }
