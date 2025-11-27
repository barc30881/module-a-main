"""
Vertex AI Response Models
Parsing and validation for Vertex AI prediction responses.
"""
from typing import Dict, Any, Optional, Union, List
from pydantic import BaseModel, Field, field_validator, ValidationError
import logging

logger = logging.getLogger(__name__)


class VertexAIPrediction(BaseModel):
    """Validated Vertex AI prediction response with comprehensive validation."""
    
    optimization_score: float = Field(..., ge=0.0, le=1.0, description="Optimization score 0-1")
    audience_type: int = Field(..., ge=0, le=5, description="Target audience type index")
    platform_scores: Dict[str, float] = Field(default_factory=dict, description="Platform affinity scores")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Prediction confidence 0-1")
    
    @field_validator("platform_scores", mode="after")
    @classmethod
    def validate_platform_scores(cls, v):
        """Ensure all platform scores are between 0 and 1."""
        for platform, score in v.items():
            if not 0.0 <= score <= 1.0:
                raise ValueError(f"Platform score for {platform} must be between 0 and 1, got {score}")
        return v
    
    @field_validator("optimization_score", "confidence", mode="after")
    @classmethod
    def validate_scores(cls, v, info):
        """Ensure scores are valid floats."""
        if not isinstance(v, (int, float)):
            raise ValueError(f"{info.field_name} must be a number, got {type(v).__name__}")
        return float(v)


def parse_vertex_prediction(prediction: Union[Dict[str, Any], List, tuple], product_id: str) -> VertexAIPrediction:
    """
    Parse and validate Vertex AI prediction response with support for multiple formats.
    
    Supports:
    - Dictionary format: {"optimization_score": 0.8, "audience_type": 1, ...}
    - List/tuple format: [optimization_score, audience_type, platform_scores, confidence]
    
    Args:
        prediction: Raw prediction from Vertex AI (dict, list, or tuple)
        product_id: Product ID for error messages
        
    Returns:
        Validated VertexAIPrediction object
        
    Raises:
        ValueError: If prediction format is invalid or validation fails
    """
    try:
        # Handle dictionary format (preferred)
        if isinstance(prediction, dict):
            return VertexAIPrediction(**prediction)
        
        # Handle list/tuple format (legacy support)
        elif isinstance(prediction, (list, tuple)):
            if len(prediction) < 2:
                raise ValueError(f"List format requires at least 2 elements, got {len(prediction)}")
            
            # Extract values with safe defaults
            optimization_score = float(prediction[0]) if len(prediction) > 0 else 0.5
            audience_type = int(prediction[1]) if len(prediction) > 1 else 0
            
            # Platform scores (could be dict or nested list)
            platform_scores = {}
            if len(prediction) > 2 and isinstance(prediction[2], dict):
                platform_scores = prediction[2]
            
            # Confidence score
            confidence = float(prediction[3]) if len(prediction) > 3 else 0.5
            
            return VertexAIPrediction(
                optimization_score=optimization_score,
                audience_type=audience_type,
                platform_scores=platform_scores,
                confidence=confidence
            )
        
        else:
            raise ValueError(f"Unsupported prediction format: {type(prediction).__name__}")
    
    except ValidationError as e:
        logger.error(
            f"Validation failed for product {product_id}: {e}",
            extra={"prediction": prediction, "product_id": product_id}
        )
        raise ValueError(f"Invalid model output for product {product_id}: {e}") from e
    
    except (ValueError, IndexError, TypeError, KeyError) as e:
        logger.error(
            f"Failed to parse prediction for product {product_id}: {e}",
            extra={"prediction": prediction, "product_id": product_id, "error_type": type(e).__name__}
        )
        raise ValueError(f"Invalid prediction format for product {product_id}: {e}") from e
