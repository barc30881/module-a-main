"""
Module A Configuration Settings

Module A Configuration Management
Meeting Reference: November 17, 2025 Requirements Document
Developer: Engr. Chidera Stanley
Reviewer: M. Abdul (Lead Engineer)

Purpose:
    Centralized configuration for Module A operations.
    All configurable values should be defined here, not hardcoded.

Deliverable: B - Configuration Management (Nov 30, 2025)
"""

import os
from typing import Dict, Any
from pathlib import Path


class ModuleAConfig:
    """Configuration settings for Module A"""
    
    # Application Settings
    APP_NAME = "Module A - Product Management Hub"
    APP_VERSION = "1.0.0"
    ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
    
    # Default Values
    DEFAULT_CURRENCY = os.getenv("DEFAULT_CURRENCY", "INR")
    DEFAULT_COUNTRY = os.getenv("DEFAULT_COUNTRY", "India")
    DEFAULT_TIMEZONE = os.getenv("DEFAULT_TIMEZONE", "UTC")
    
    # Brand Configuration
    DEFAULT_BRAND = os.getenv("DEFAULT_BRAND", "")
    
    # API Configuration
    API_TIMEOUT = int(os.getenv("API_TIMEOUT", "30"))
    API_RETRY_COUNT = int(os.getenv("API_RETRY_COUNT", "3"))
    API_RETRY_DELAY = int(os.getenv("API_RETRY_DELAY", "5"))
    
    # File Upload Limits
    MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "50"))
    MAX_BATCH_SIZE = int(os.getenv("MAX_BATCH_SIZE", "1000"))
    ALLOWED_IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp", ".gif"]
    ALLOWED_UPLOAD_EXTENSIONS = [".csv", ".xlsx", ".json"]
    
    # Payload Size Limits (DoS Prevention)
    MAX_JSON_PAYLOAD_MB = int(os.getenv("MAX_JSON_PAYLOAD_MB", "10"))
    MAX_CSV_CONTENT_MB = int(os.getenv("MAX_CSV_CONTENT_MB", "50"))
    JOB_DATA_TRUNCATE_KB = int(os.getenv("JOB_DATA_TRUNCATE_KB", "50"))
    
    # Validation Rules
    MIN_TITLE_LENGTH = int(os.getenv("MIN_TITLE_LENGTH", "3"))
    MAX_TITLE_LENGTH = int(os.getenv("MAX_TITLE_LENGTH", "200"))
    MIN_DESCRIPTION_LENGTH = int(os.getenv("MIN_DESCRIPTION_LENGTH", "10"))
    MAX_DESCRIPTION_LENGTH = int(os.getenv("MAX_DESCRIPTION_LENGTH", "10000"))
    MIN_PRICE = float(os.getenv("MIN_PRICE", "0"))
    
    # Database Configuration (if needed)
    DATABASE_URL = os.getenv("DATABASE_URL", "")
    DB_POOL_SIZE = int(os.getenv("DB_POOL_SIZE", "10"))
    
    # Redis Configuration (if needed)
    REDIS_URL = os.getenv("REDIS_URL", "")
    CACHE_TTL = int(os.getenv("CACHE_TTL", "3600"))
    
    # Storage Configuration
    STORAGE_TYPE = os.getenv("STORAGE_TYPE", "local")  # local, s3, gcs
    STORAGE_BUCKET = os.getenv("STORAGE_BUCKET", "")
    STORAGE_PATH = os.getenv("STORAGE_PATH", "./data/uploads")
    
    # Logging Configuration
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    # MOD80 Output Defaults
    MOD80_DEFAULT_CHANNEL = os.getenv("MOD80_DEFAULT_CHANNEL", "Website")
    MOD80_DEFAULT_PRIORITY = os.getenv("MOD80_DEFAULT_PRIORITY", "Medium")
    MOD80_DEFAULT_DURATION = int(os.getenv("MOD80_DEFAULT_DURATION", "360"))
    
    # MOD60 Output Defaults
    MOD60_DEFAULT_TONE = os.getenv("MOD60_DEFAULT_TONE", "Professional")
    MOD60_DEFAULT_PRIORITY = os.getenv("MOD60_DEFAULT_PRIORITY", "Primary")
    MOD60_SEND_TIME = os.getenv("MOD60_SEND_TIME", "10:00")
    
    # External API Endpoints
    MOD1000_API_URL = os.getenv("MOD1000_API_URL", "")
    MOD1000_API_KEY = os.getenv("MOD1000_API_KEY", "")
    
    # Feature Flags
    ENABLE_AUTO_TAGGING = os.getenv("ENABLE_AUTO_TAGGING", "true").lower() == "true"
    ENABLE_IMAGE_VALIDATION = os.getenv("ENABLE_IMAGE_VALIDATION", "true").lower() == "true"
    ENABLE_DUPLICATE_DETECTION = os.getenv("ENABLE_DUPLICATE_DETECTION", "false").lower() == "true"
    
    @classmethod
    def to_dict(cls) -> Dict[str, Any]:
        """Convert configuration to dictionary"""
        return {
            key: value
            for key, value in cls.__dict__.items()
            if not key.startswith("_") and key.isupper()
        }
    
    @classmethod
    def validate(cls) -> bool:
        """Validate required configuration"""
        # Add validation logic for required settings
        return True


class EnvironmentConfig:
    """Environment-specific configurations"""
    
    @staticmethod
    def get_config() -> ModuleAConfig:
        """Get configuration based on environment"""
        env = os.getenv("ENVIRONMENT", "development")
        
        if env == "production":
            return ProductionConfig()
        elif env == "staging":
            return StagingConfig()
        else:
            return DevelopmentConfig()


class DevelopmentConfig(ModuleAConfig):
    """Development environment configuration"""
    DEBUG = True
    LOG_LEVEL = "DEBUG"


class StagingConfig(ModuleAConfig):
    """Staging environment configuration"""
    DEBUG = False
    LOG_LEVEL = "INFO"


class ProductionConfig(ModuleAConfig):
    """Production environment configuration"""
    DEBUG = False
    LOG_LEVEL = "WARNING"
    API_TIMEOUT = 60
    MAX_FILE_SIZE_MB = 100


# Get current configuration
config = EnvironmentConfig.get_config()
