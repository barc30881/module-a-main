"""
Vertex AI Service
Google Cloud Vertex AI integration for machine learning.
"""
import logging
import time
import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

# Google Cloud imports
try:
    from google.cloud import aiplatform
    from google.oauth2 import service_account
    from google.api_core import exceptions as google_exceptions
    VERTEX_AI_AVAILABLE = True
except ImportError:
    VERTEX_AI_AVAILABLE = False

from .vertex_ai_exceptions import (
    VertexAIError,
    VertexAITransientError,
    VertexAIClientError,
    TooManyRequestsError
)

logger = logging.getLogger(__name__)


# ============================================================================
# Helper Classes - Rate Limiting, Circuit Breaker, Metrics
# ============================================================================

class VertexAIRateLimiter:
    """Simple rate limiter to prevent API quota exhaustion."""
    
    def __init__(self, max_requests_per_hour: int):
        self.max_requests = max_requests_per_hour
        self.requests = []
    
    def check_and_record(self):
        """Check if request is allowed and record it."""
        import time
        current_time = time.time()
        # Remove requests older than 1 hour
        self.requests = [t for t in self.requests if current_time - t < 3600]
        
        if len(self.requests) >= self.max_requests:
            raise TooManyRequestsError(
                f"Rate limit exceeded: {len(self.requests)}/{self.max_requests} requests in last hour"
            )
        
        self.requests.append(current_time)


class CircuitBreaker:
    """Circuit breaker pattern for resilient API calls."""
    
    def __init__(self, failure_threshold: int, timeout_seconds: int, expected_exception):
        self.failure_threshold = failure_threshold
        self.timeout_seconds = timeout_seconds
        self.expected_exception = expected_exception
        self.failure_count = 0
        self.last_failure_time = None
        self.state = "closed"  # closed, open, half_open
    
    def call(self, func, *args, **kwargs):
        """Execute function with circuit breaker protection."""
        import time
        
        # Check if circuit should reset
        if self.state == "open":
            if time.time() - self.last_failure_time > self.timeout_seconds:
                self.state = "half_open"
                self.failure_count = 0
            else:
                raise VertexAITransientError("Circuit breaker is open")
        
        try:
            result = func(*args, **kwargs)
            # Success - reset circuit
            if self.state == "half_open":
                self.state = "closed"
            self.failure_count = 0
            return result
            
        except self.expected_exception as e:
            self.failure_count += 1
            self.last_failure_time = time.time()
            
            if self.failure_count >= self.failure_threshold:
                self.state = "open"
                logger.warning(f"Circuit breaker opened after {self.failure_count} failures")
            
            raise


class VertexAIMetrics:
    """Metrics data class for monitoring Vertex AI calls."""
    
    def __init__(
        self,
        endpoint_id: str,
        start_time: datetime,
        duration_ms: float,
        status: str,
        error_type: Optional[str],
        instance_count: int,
        prediction_count: int,
        retry_count: int,
        model_version: Optional[str] = None
    ):
        self.endpoint_id = endpoint_id
        self.start_time = start_time
        self.duration_ms = duration_ms
        self.status = status
        self.error_type = error_type
        self.instance_count = instance_count
        self.prediction_count = prediction_count
        self.retry_count = retry_count
        self.model_version = model_version


def record_metrics(metrics: VertexAIMetrics):
    """Record metrics for monitoring (extend with your monitoring system)."""
    # Structured logging for better observability
    logger.info(
        "vertex_ai_prediction_complete",
        extra={
            "endpoint_id": metrics.endpoint_id,
            "status": metrics.status,
            "duration_ms": round(metrics.duration_ms, 2),
            "instance_count": metrics.instance_count,
            "prediction_count": metrics.prediction_count,
            "error_type": metrics.error_type,
            "model_version": metrics.model_version,
            "retry_count": metrics.retry_count,
            "timestamp": metrics.start_time.isoformat()
        }
    )
    
    # TODO: Send to monitoring system (Prometheus, Datadog, CloudWatch, etc.)
    # Example: prometheus_client.Counter('vertex_ai_predictions_total').inc()
    # Example: statsd.increment('vertex_ai.predictions', tags=[f'status:{metrics.status}'])


# ============================================================================
# Vertex AI Service
# ============================================================================


class VertexAIService:
    """Service for interacting with Google Cloud Vertex AI."""
    
    def __init__(
        self,
        project_id: str,
        location: str = "us-central1",
        credentials_path: Optional[str] = None,
        max_requests_per_hour: int = 100,
        max_instances_per_request: int = 100,
        circuit_breaker_threshold: int = 5,
        circuit_breaker_timeout: int = 60
    ):
        """
        Initialize Vertex AI service with security best practices.
        
        Args:
            project_id: GCP project ID
            location: GCP region
            credentials_path: Optional path to service account JSON (use Secret Manager in production)
            max_requests_per_hour: Rate limit for API calls
            max_instances_per_request: Maximum instances per prediction request
            circuit_breaker_threshold: Failures before opening circuit
            circuit_breaker_timeout: Seconds before retrying after circuit open
        """
        self.project_id = project_id
        self.location = location
        self.max_instances_per_request = max_instances_per_request
        self.logger = logger
        
        # Initialize rate limiter
        self.rate_limiter = VertexAIRateLimiter(max_requests_per_hour)
        
        # Initialize circuit breaker
        self.circuit_breaker = CircuitBreaker(
            failure_threshold=circuit_breaker_threshold,
            timeout_seconds=circuit_breaker_timeout,
            expected_exception=VertexAITransientError
        )
        
        # Initialize Vertex AI with proper credential handling
        if VERTEX_AI_AVAILABLE:
            self._init_vertex_ai(credentials_path)
        else:
            logger.warning("Vertex AI SDK not available - running in mock mode")
    
    def _init_vertex_ai(self, credentials_path: Optional[str]):
        """
        Initialize Vertex AI with secure credential handling and validation.
        
        Args:
            credentials_path: Path to service account JSON file
        """
        try:
            if credentials_path:
                # Validate credentials path exists
                if not os.path.exists(credentials_path):
                    raise VertexAIClientError(f"Credentials file not found: {credentials_path}")
                
                # Validate it's a valid JSON service account file
                try:
                    with open(credentials_path, 'r') as f:
                        cred_data = json.load(f)
                        # Verify it has required service account fields
                        required_fields = ['type', 'project_id', 'private_key', 'client_email']
                        missing = [field for field in required_fields if field not in cred_data]
                        if missing:
                            raise VertexAIClientError(
                                f"Invalid service account file, missing fields: {missing}"
                            )
                        if cred_data.get('type') != 'service_account':
                            raise VertexAIClientError(
                                f"Invalid credentials type: {cred_data.get('type')}, expected 'service_account'"
                            )
                except json.JSONDecodeError as e:
                    raise VertexAIClientError(f"Credentials file is not valid JSON: {e}")
                except IOError as e:
                    raise VertexAIClientError(f"Cannot read credentials file: {e}")
                
                # FIX #1 & #4: Use explicit validated credentials
                credentials = service_account.Credentials.from_service_account_file(
                    credentials_path
                )
                aiplatform.init(
                    project=self.project_id,
                    location=self.location,
                    credentials=credentials
                )
                logger.info(f"Initialized Vertex AI with service account credentials")
            else:
                # Use Application Default Credentials (ADC)
                aiplatform.init(
                    project=self.project_id,
                    location=self.location
                )
                logger.info(f"Initialized Vertex AI with ADC for project {self.project_id}")
        except VertexAIClientError:
            # Re-raise our custom errors
            raise
        except Exception as e:
            logger.error(f"Failed to initialize Vertex AI: {e}")
            raise VertexAIClientError(f"Vertex AI initialization failed: {e}")
    
    def predict(
        self,
        endpoint_id: str,
        instances: List[Any],
        parameters: Optional[Dict[str, Any]] = None,
        enable_retry: bool = True
    ) -> Dict[str, Any]:
        """
        Make prediction using Vertex AI endpoint with security controls.
        
        Args:
            endpoint_id: Vertex AI endpoint ID
            instances: List of prediction instances
            parameters: Optional prediction parameters
            enable_retry: Whether to enable retry logic
            
        Returns:
            Dict with predictions and metadata
            
        Raises:
            TooManyRequestsError: If rate limit exceeded
            VertexAITransientError: For transient errors
            VertexAIClientError: For client errors
        """
        # FIX #3: Validate instance count
        if len(instances) > self.max_instances_per_request:
            raise ValueError(
                f"Too many instances: {len(instances)} > {self.max_instances_per_request}"
            )
        
        # FIX #3: Check rate limit
        self.rate_limiter.check_and_record()
        
        # Use circuit breaker for resilience
        if enable_retry:
            return self.circuit_breaker.call(
                self._predict_internal,
                endpoint_id,
                instances,
                parameters
            )
        else:
            return self._predict_internal(endpoint_id, instances, parameters)
    
    def _predict_internal(
        self,
        endpoint_id: str,
        instances: List[Any],
        parameters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Internal prediction method with metrics and error handling.
        
        Args:
            endpoint_id: Vertex AI endpoint ID
            instances: List of prediction instances
            parameters: Optional prediction parameters
            
        Returns:
            Dict with predictions and metadata
        """
        start_time = time.time()
        metrics = VertexAIMetrics(
            endpoint_id=endpoint_id,
            start_time=datetime.utcnow(),
            duration_ms=0,
            status="pending",
            error_type=None,
            instance_count=len(instances),
            prediction_count=0,
            retry_count=0
        )
        
        try:
            self.logger.info(f"Making prediction with endpoint: {endpoint_id}, instances: {len(instances)}")
            
            if not VERTEX_AI_AVAILABLE:
                # Mock response for testing
                predictions = [{"optimization_score": 0.75, "audience_type": 0, "platform_scores": {}, "confidence": 0.5}] * len(instances)
                model_version = "mock-v1.0.0"
            else:
                # Real Vertex AI call
                endpoint = aiplatform.Endpoint(endpoint_id)
                response = endpoint.predict(instances=instances, parameters=parameters or {})
                
                predictions = response.predictions
                model_version = getattr(response, "model_version_id", None)
                model_resource_name = getattr(response, "model", None)
                deployed_model_id = getattr(response, "deployed_model_id", endpoint_id)
                
                # FIX #6: Model version validation
                logger.info(f"Prediction completed with model version: {model_version}, resource: {model_resource_name}")
                
                # Validate expected model version if configured
                from app.core.config import settings
                if settings.VERTEX_AI_EXPECTED_MODEL_VERSION and model_version:
                    if model_version != settings.VERTEX_AI_EXPECTED_MODEL_VERSION:
                        logger.warning(
                            f"Model version mismatch: expected {settings.VERTEX_AI_EXPECTED_MODEL_VERSION}, "
                            f"got {model_version}. Predictions may differ from expected behavior."
                        )
            
            # FIX #4: Record success metrics
            metrics.status = "success"
            metrics.prediction_count = len(predictions)
            metrics.model_version = model_version
            
            # FIX #5: Return success with proper structure (don't return error dict)
            return {
                "predictions": predictions,
                "deployed_model_id": deployed_model_id if not VERTEX_AI_AVAILABLE else endpoint_id,
                "model_version": model_version,
                "model_resource_name": model_resource_name if not VERTEX_AI_AVAILABLE else None,
                "status": "success",
                "instance_count": len(instances),
                "prediction_count": len(predictions)
            }
            
        except google_exceptions.ServiceUnavailable as e:
            metrics.status = "error"
            metrics.error_type = "ServiceUnavailable"
            self.logger.error(f"Vertex AI service unavailable: {e}")
            raise VertexAITransientError(f"Service unavailable: {e}") from e
            
        except google_exceptions.TooManyRequests as e:
            metrics.status = "error"
            metrics.error_type = "TooManyRequests"
            self.logger.error(f"Vertex AI rate limit exceeded: {e}")
            raise VertexAITransientError(f"Rate limit exceeded: {e}") from e
            
        except google_exceptions.DeadlineExceeded as e:
            metrics.status = "error"
            metrics.error_type = "DeadlineExceeded"
            self.logger.error(f"Vertex AI request timeout: {e}")
            raise VertexAITransientError(f"Request timeout: {e}") from e
            
        except google_exceptions.NotFound as e:
            metrics.status = "error"
            metrics.error_type = "NotFound"
            self.logger.error(f"Vertex AI endpoint not found: {e}")
            raise VertexAIClientError(f"Endpoint not found: {e}") from e
            
        except google_exceptions.PermissionDenied as e:
            metrics.status = "error"
            metrics.error_type = "PermissionDenied"
            self.logger.error(f"Vertex AI permission denied: {e}")
            raise VertexAIClientError(f"Permission denied: {e}") from e
            
        except Exception as e:
            metrics.status = "error"
            metrics.error_type = type(e).__name__
            self.logger.error(f"Prediction failed: {e}")
            raise VertexAIError(f"Prediction failed: {e}") from e
            
        finally:
            # FIX #4: Always record metrics
            metrics.duration_ms = (time.time() - start_time) * 1000
            record_metrics(metrics)
    
    def health_check(self, endpoint_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Check if Vertex AI endpoint is healthy and responsive.
        
        Args:
            endpoint_id: Optional endpoint ID to check (uses default if not provided)
        
        Returns:
            Dict with health status and details
        """
        from app.core.config import settings
        
        endpoint_to_check = endpoint_id or settings.VERTEX_AI_ENDPOINT_ID
        
        if not endpoint_to_check:
            return {
                "healthy": False,
                "error": "No endpoint ID configured",
                "circuit_breaker_state": self.circuit_breaker.state
            }
        
        try:
            # Send minimal test instance
            result = self.predict(
                endpoint_id=endpoint_to_check,
                instances=[{"test": True, "health_check": True}],
                parameters={"health_check": True},
                enable_retry=False
            )
            
            is_healthy = result["status"] == "success"
            
            return {
                "healthy": is_healthy,
                "endpoint_id": endpoint_to_check,
                "model_version": result.get("model_version"),
                "circuit_breaker_state": self.circuit_breaker.state,
                "rate_limiter_requests": len(self.rate_limiter.requests)
            }
            
        except Exception as e:
            logger.error(f"Vertex AI health check failed: {e}")
            return {
                "healthy": False,
                "endpoint_id": endpoint_to_check,
                "error": str(e),
                "error_type": type(e).__name__,
                "circuit_breaker_state": self.circuit_breaker.state
            }
    
    def get_model_info(self, model_id: str) -> Dict[str, Any]:
        """Get comprehensive information about a trained model."""
        self.logger.info(f"Fetching info for model: {model_id}")
        try:
            if not VERTEX_AI_AVAILABLE:
                return {
                    "name": "Sample Model",
                    "version": "1.0.0",
                    "framework": "tensorflow",
                    "description": "Mock model for testing"
                }
            
            model = aiplatform.Model(model_id)
            return {
                "name": model.display_name,
                "version": model.version_id,
                "framework": getattr(model, "framework", "unknown"),
                "resource_name": model.resource_name,
                "create_time": getattr(model, "create_time", None),
                "update_time": getattr(model, "update_time", None),
                "description": getattr(model, "description", ""),
                "labels": getattr(model, "labels", {})
            }
        except google_exceptions.NotFound as e:
            self.logger.error(f"Model not found: {model_id}")
            raise VertexAIClientError(f"Model not found: {model_id}") from e
        except Exception as e:
            self.logger.error(f"Failed to get model info: {e}")
            raise VertexAIClientError(f"Failed to get model info: {e}") from e
