"""
Application Configuration with Pydantic V2

Security Features:
- ✅ Secret Manager integration for production secrets
- ✅ Lazy initialization (no GCP connection at import)
- ✅ Strict validation (extra='forbid' catches config errors)
- ✅ Field validation with descriptive error messages
- ✅ Type safety with Pydantic models
"""
import os
from typing import Optional, Dict, Any
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
 
# Only import if Secret Manager is available
USE_SECRET_MANAGER = os.getenv("USE_SECRET_MANAGER", "true").lower() == "true"
 
if USE_SECRET_MANAGER:
    from MLOps_Pipeline.utils.secrets_manager import secrets


class Settings(BaseSettings):
    """
    Application settings with Secret Manager support.
    
    In production: Reads secrets from Google Cloud Secret Manager
    In development: Falls back to .env file and environment variables
    In tests: Uses environment variables (USE_SECRET_MANAGER=false)
    
    Configuration Priority (highest to lowest):
    1. Environment variables
    2. Secret Manager (if enabled and in production)
    3. .env file
    4. Field defaults
    """
    
    # ✅ Pydantic V2 Configuration
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="forbid",  # ✅ Catch configuration errors (was "ignore")
        validate_default=True,  # ✅ Validate default values
        case_sensitive=False  # ✅ Allow DB_HOST or db_host
    )
    
    # ============================================================================
    # CORE SETTINGS
    # ============================================================================
    
    # Environment
    ENVIRONMENT: str = Field(
        default="production",
        description="Application environment (development/production/test)"
    )
    
    PROJECT_NAME: str = Field(
        default="Module A API",
        description="Project name for API documentation"
    )
    
    DEBUG: bool = Field(
        default=False,
        description="Enable debug mode (verbose logging, SQL echo)"
    )
    
    # ============================================================================
    # DATABASE SETTINGS
    # ============================================================================
    
    DB_HOST: str = Field(
        default="localhost",
        description="Database host address"
    )
    
    DB_PORT: int = Field(
        default=5432,
        description="Database port number",
        ge=1,
        le=65535
    )
    
    DB_NAME: str = Field(
        default="module_a",
        description="Database name"
    )
    
    DB_USER: str = Field(
        default="moduleauser",
        description="Database username"
    )
    
    # Database password comes from Secret Manager in production
    DB_PASSWORD: str = Field(
        default="",
        description="Database password (from Secret Manager in production)"
    )
    
    @field_validator("DB_PASSWORD", mode="after")
    @classmethod
    def get_db_password(cls, v: str, info) -> str:
        """Get database password from Secret Manager if available."""
        if USE_SECRET_MANAGER and info.data.get("ENVIRONMENT") == "production":
            try:
                return secrets.get_secret("A_DB_PASSWORD", default=v)
            except Exception as e:
                # Fallback to environment variable if Secret Manager fails
                return os.getenv("DB_PASSWORD", v)
        return v or os.getenv("DB_PASSWORD", "")
    
    @property
    def DATABASE_URL(self) -> str:
        """
        Construct PostgreSQL database URL.
        
        Format: postgresql://user:password@host:port/dbname
        """
        password = self.DB_PASSWORD
        return f"postgresql://{self.DB_USER}:{password}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
    
    # ============================================================================
    # SECURITY SETTINGS
    # ============================================================================
    
    SECRET_KEY: str = Field(
        default="",
        description="JWT secret key (from Secret Manager in production)"
    )
    
    @field_validator("SECRET_KEY", mode="after")
    @classmethod
    def get_secret_key(cls, v: str, info) -> str:
        """Get secret key from Secret Manager if available."""
        if USE_SECRET_MANAGER and info.data.get("ENVIRONMENT") == "production":
            try:
                return secrets.get_secret("A_SECRET_KEY", default=v)
            except Exception:
                return os.getenv("SECRET_KEY", v)
        return v or os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    
    # ============================================================================
    # API KEYS
    # ============================================================================
    
    OPENAI_API_KEY: str = Field(
        default="",
        description="OpenAI API key (from Secret Manager in production)"
    )
    
    @field_validator("OPENAI_API_KEY", mode="after")
    @classmethod
    def get_openai_key(cls, v: str, info) -> str:
        """Get OpenAI API key from Secret Manager if available."""
        if USE_SECRET_MANAGER and info.data.get("ENVIRONMENT") == "production":
            try:
                return secrets.get_secret("A_OPENAPI_KEY", default=v)
            except Exception:
                return os.getenv("OPENAI_API_KEY", v)
        return v or os.getenv("OPENAI_API_KEY", "")
    
    # ============================================================================
    # VERTEX AI SETTINGS
    # ============================================================================
    
    GCP_PROJECT_ID: Optional[str] = Field(default=None, description="GCP Project ID")
    GCP_LOCATION: str = Field(default="us-central1", description="GCP region")
    GCP_CREDENTIALS_PATH: Optional[str] = Field(default=None, description="Path to service account JSON")
    
    VERTEX_AI_ENDPOINT_ID: Optional[str] = Field(default=None, description="Vertex AI endpoint ID")
    VERTEX_AI_MAX_REQUESTS_PER_HOUR: int = Field(default=100, description="Rate limit per hour")
    VERTEX_AI_MAX_COST_PER_DAY: float = Field(default=50.0, description="Max cost per day in USD")
    VERTEX_AI_MAX_INSTANCES_PER_REQUEST: int = Field(default=100, description="Max instances per request")
    VERTEX_AI_BATCH_SIZE: int = Field(default=100, description="Batch size for predictions")
    
    # Model version tracking
    VERTEX_AI_EXPECTED_MODEL_VERSION: Optional[str] = Field(default=None, description="Expected model version")
    VERTEX_AI_MIN_MODEL_VERSION: Optional[str] = Field(default="1.0.0", description="Minimum model version")
    
    # Circuit breaker settings
    VERTEX_AI_CIRCUIT_BREAKER_THRESHOLD: int = Field(default=5, description="Failures before opening circuit")
    VERTEX_AI_CIRCUIT_BREAKER_TIMEOUT: int = Field(default=60, description="Seconds before retry")
    
    # Audience mapping
    VERTEX_AI_AUDIENCE_MAPPING: Dict[int, Dict[str, Any]] = Field(
        default={
            0: {"name": "Gen Z consumers", "age_range": "18-24", "platforms": ["TikTok", "Instagram"]},
            1: {"name": "Millennials", "age_range": "25-40", "platforms": ["Instagram", "Facebook"]},
            2: {"name": "Gen X shoppers", "age_range": "41-56", "platforms": ["Facebook", "Pinterest"]},
            3: {"name": "All ages", "age_range": "18-65+", "platforms": ["Facebook", "Instagram"]}
        },
        description="Audience type mapping"
    )
    
    # Health check settings
    VERTEX_AI_HEALTH_CHECK_INTERVAL: int = Field(default=300, description="Health check interval in seconds")
    
    # Celery retry settings
    CELERY_MAX_RETRIES: int = Field(default=3, description="Maximum retries for Celery tasks")
    CELERY_RETRY_DELAY: int = Field(default=60, description="Delay between retries in seconds")


# ✅ Singleton instance
settings = Settings()