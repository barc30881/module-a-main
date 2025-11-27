from pydantic import BaseModel, Field
from typing import List, Dict, Optional
from datetime import datetime

class PlatformRecommendation(BaseModel):
    platform: str = Field(..., description="Social media platform")
    score: float = Field(..., description="Platform affinity score 0-1")
    format: str = Field(..., description="Recommended content format")
    optimal_posting_times: List[str] = Field(..., description="Optimal posting times")
    content_angle: str = Field(..., description="Recommended content angle")

class TargetAudience(BaseModel):
    primary: str = Field(..., description="Primary audience segment")
    secondary: List[str] = Field(..., description="Secondary audience segments")
    demographics: Dict[str, str] = Field(..., description="Demographic details")

class OptimizedProduct(BaseModel):
    product_id: str = Field(..., description="Original product ID")
    optimization_score: float = Field(..., description="Overall optimization score 0-1")
    target_audience: TargetAudience
    recommended_platforms: List[PlatformRecommendation]
    key_selling_points: List[str]
    content_angles: List[str]
    predicted_engagement: float = Field(..., description="Predicted engagement score")
    processing_timestamp: datetime = Field(default_factory=datetime.now)

class MOD80Output(BaseModel):
    optimized_products: List[OptimizedProduct]
    batch_id: str = Field(..., description="Processing batch ID")
    processing_metadata: Dict[str, str] = Field(default={})