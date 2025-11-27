"""
Celery tasks for processing MOD56 to MOD80 transformations
"""
import logging
from typing import Dict, Any, List, Optional
from celery import Task

from app.services.vertex_ai import VertexAIService
from app.services.vertex_ai_exceptions import (
    VertexAITransientError,
    VertexAIClientError
)
from app.services.vertex_ai_models import parse_vertex_prediction
from app.core.config import settings

logger = logging.getLogger(__name__)


class CallbackTask(Task):
    """Base task with callbacks"""
    pass


# FIX #5: Proper exception handling for Celery retries
from worker.celery_app import app

@app.task(
    base=CallbackTask,
    bind=True,
    max_retries=settings.CELERY_MAX_RETRIES,
    autoretry_for=(VertexAITransientError,),  # Auto-retry transient errors
    dont_autoretry_for=(VertexAIClientError,),  # Don't retry client errors
    default_retry_delay=settings.CELERY_RETRY_DELAY
)
def process_mod56_to_mod80(self, job_id: str, mod56_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Process MOD56 input to generate MOD80 recommendations using Vertex AI.
    
    Args:
        job_id: Unique job identifier
        mod56_data: Input data in MOD56 format
        
    Returns:
        Dict with MOD80 output format
        
    Raises:
        VertexAITransientError: For retryable errors
        VertexAIClientError: For non-retryable errors
    """
    logger.info(f"Processing job {job_id} with {len(mod56_data.get('products', []))} products")
    
    try:
        # Initialize Vertex AI service
        vertex_ai = VertexAIService(
            project_id=settings.GCP_PROJECT_ID,
            location=settings.GCP_LOCATION,
            credentials_path=settings.GCP_CREDENTIALS_PATH,
            max_requests_per_hour=settings.VERTEX_AI_MAX_REQUESTS_PER_HOUR,
            max_instances_per_request=settings.VERTEX_AI_MAX_INSTANCES_PER_REQUEST
        )
        
        # Generate recommendations
        recommendations = _generate_recommendations_with_vertex_ai(
            vertex_ai=vertex_ai,
            mod56_data=mod56_data,
            job_id=job_id
        )
        
        # Format output
        mod80_output = _format_mod80_output(
            mod56_input=mod56_data,
            recommendations=recommendations,
            job_id=job_id
        )
        
        logger.info(f"Job {job_id} completed successfully")
        return mod80_output
        
    except VertexAITransientError as e:
        # FIX #5: Raise exception for Celery to handle retry
        logger.warning(f"Transient error in job {job_id}, will retry: {e}")
        raise
        
    except VertexAIClientError as e:
        # FIX #5: Don't retry client errors
        logger.error(f"Client error in job {job_id}, won't retry: {e}")
        raise
        
    except Exception as e:
        logger.error(f"Unexpected error in job {job_id}: {e}")
        raise


def _generate_recommendations_with_vertex_ai(
    vertex_ai: VertexAIService,
    mod56_data: Dict[str, Any],
    job_id: str
) -> Dict[str, Any]:
    """
    Generate product recommendations using Vertex AI.
    
    Args:
        vertex_ai: Vertex AI service instance
        mod56_data: Input data
        job_id: Job identifier
        
    Returns:
        Dict with recommendations per product
    """
    products = mod56_data.get("products", [])
    
    if not products:
        logger.warning(f"No products in job {job_id}")
        return {}
    
    # FIX #11: Batch processing for large product lists
    instances = []
    for product in products:
        instance = {
            "product_id": product.get("id"),
            "title": product.get("title", ""),
            "description": product.get("description", ""),
            "price": product.get("price", 0.0),
            "category": product.get("category", ""),
            "features": product.get("features", [])
        }
        instances.append(instance)
    
    # Process in batches
    predictions = _batch_predict(
        vertex_ai=vertex_ai,
        endpoint_id=settings.VERTEX_AI_ENDPOINT_ID,
        instances=instances,
        batch_size=settings.VERTEX_AI_BATCH_SIZE
    )
    
    # FIX #2: Validate and parse predictions
    recommendations = {}
    for i, (product, prediction) in enumerate(zip(products, predictions)):
        product_id = product.get("id")
        
        try:
            # Parse and validate prediction
            validated_prediction = parse_vertex_prediction(prediction, product_id)
            
            # FIX #9: Use configurable audience mapping
            audience_config = settings.VERTEX_AI_AUDIENCE_MAPPING.get(
                validated_prediction.audience_type,
                settings.VERTEX_AI_AUDIENCE_MAPPING[3]  # Default to "All ages"
            )
            
            recommendations[product_id] = {
                "optimization_score": validated_prediction.optimization_score,
                "target_audience": audience_config["name"],
                "audience_age_range": audience_config["age_range"],
                "recommended_platforms": audience_config["platforms"],
                "platform_scores": validated_prediction.platform_scores,
                "confidence": validated_prediction.confidence
            }
            
        except ValueError as e:
            # FIX #2: Explicit error handling for invalid predictions
            logger.error(f"Invalid prediction for product {product_id} in job {job_id}: {e}")
            # Use fallback values
            recommendations[product_id] = {
                "optimization_score": 0.5,
                "target_audience": "All ages",
                "audience_age_range": "18-65+",
                "recommended_platforms": ["Facebook", "Instagram"],
                "platform_scores": {},
                "confidence": 0.0,
                "error": str(e)
            }
    
    return recommendations


def _batch_predict(
    vertex_ai: VertexAIService,
    endpoint_id: str,
    instances: List[Dict],
    batch_size: int = 100
) -> List[Any]:
    """
    Process predictions in batches to avoid size limits (FIX #11).
    
    Args:
        vertex_ai: Vertex AI service instance
        endpoint_id: Endpoint to use
        instances: All instances to predict
        batch_size: Max instances per request
        
    Returns:
        Combined predictions from all batches
    """
    all_predictions = []
    
    for i in range(0, len(instances), batch_size):
        batch = instances[i:i + batch_size]
        logger.info(f"Processing batch {i//batch_size + 1}, size={len(batch)}")
        
        result = vertex_ai.predict(
            endpoint_id=endpoint_id,
            instances=batch
        )
        
        # FIX #5: Trust exception handling - predict() raises exceptions on error
        # If we get here, prediction succeeded
        all_predictions.extend(result["predictions"])
    
    return all_predictions


def _format_mod80_output(
    mod56_input: Dict[str, Any],
    recommendations: Dict[str, Any],
    job_id: str
) -> Dict[str, Any]:
    """
    Format output in MOD80 format.
    
    Args:
        mod56_input: Original input (dict or Pydantic model)
        recommendations: Generated recommendations
        job_id: Job identifier
        
    Returns:
        MOD80 formatted output
    """
    products_with_recommendations = []
    
    # Handle both dict and Pydantic model input
    if isinstance(mod56_input, dict):
        products = mod56_input.get("products", [])
    elif hasattr(mod56_input, "products"):
        # Pydantic model with products attribute
        products = mod56_input.products
    else:
        # Assume it's already a list of products
        products = mod56_input if isinstance(mod56_input, list) else [mod56_input]
    
    for product in products:
        # Get product ID
        if isinstance(product, dict):
            product_id = product.get("id") or product.get("product_id")
            product_dict = product
        elif hasattr(product, "product_id"):
            product_id = product.product_id
            # Convert Pydantic model to dict
            if hasattr(product, "model_dump"):
                product_dict = product.model_dump()
            elif hasattr(product, "dict"):
                product_dict = product.dict()
            else:
                product_dict = {"product_id": product_id}
        else:
            product_id = None
            product_dict = {}
        
        recommendation = recommendations.get(product_id, {})
        
        products_with_recommendations.append({
            **product_dict,
            "recommendations": recommendation
        })
    
    return {
        "job_id": job_id,
        "status": "completed",
        "products": products_with_recommendations,
        "metadata": {
            "total_products": len(products_with_recommendations),
            "model_version": "vertex-ai"
        }
    }


# FIX #10: Health check task
@app.task
def check_vertex_ai_health():
    """
    Periodic health check for Vertex AI endpoint.
    
    Returns:
        Dict with health status
    """
    if not settings.VERTEX_AI_ENDPOINT_ID:
        return {"status": "disabled", "message": "Vertex AI not configured"}
    
    try:
        vertex_ai = VertexAIService(
            project_id=settings.GCP_PROJECT_ID,
            location=settings.GCP_LOCATION,
            credentials_path=settings.GCP_CREDENTIALS_PATH
        )
        
        is_healthy = vertex_ai.health_check()
        
        if not is_healthy:
            logger.error("Vertex AI endpoint is unhealthy - consider pausing job queue")
            # TODO: Send alert to monitoring system
            
        return {
            "status": "healthy" if is_healthy else "unhealthy",
            "endpoint_id": settings.VERTEX_AI_ENDPOINT_ID
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {"status": "error", "error": str(e)}


# FIX #10: Setup periodic health checks
@app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """Setup periodic health checks"""
    # Use configurable health check interval
    sender.add_periodic_task(
        float(settings.VERTEX_AI_HEALTH_CHECK_INTERVAL),
        check_vertex_ai_health.s(),
        name='vertex-ai-health-check'
    )
