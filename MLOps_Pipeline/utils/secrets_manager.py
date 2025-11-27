import logging
import os
from functools import lru_cache
from typing import Optional

from google.cloud import secretmanager
from google.api_core import exceptions

logger = logging.getLogger(__name__)

class SecretsManager:
    """
    Secure access to Google Cloud Secret Manager
    Usage:
        secrets = SecretsManager()
        api_key = secrets.get_secret("A_OPENAPI_KEY")
    """

    def __init__(self, project_id: Optional[str] = None):
        """
        Initialize Secret Manager client with lazy connection.
        
        Args:
            project_id: GCP project ID. Defaults to env var or 'ai92-shared'
        
        Note:
            Client connection is lazy - not created until first secret access.
            This allows the class to be imported in test environments without GCP credentials.
        """
        self.project_id = project_id or os.getenv("GCP_PROJECT_ID", "ai92-shared")
        self._client = None  # ✅ Lazy initialization - don't connect at import time
        logger.info(f"SecretsManager initialized for project: {self.project_id} (lazy mode)")
    
    @property
    def client(self):
        """
        Get Secret Manager client with lazy initialization.
        
        ✅ Security: Only connects when first secret is accessed
        ✅ Testing: Can import module in tests without GCP credentials
        ✅ Performance: Avoids connection overhead if secrets aren't needed
        """
        if self._client is None:
            # Skip in test environments
            if os.getenv("PYTEST_CURRENT_TEST"):
                logger.warning("Running in pytest - skipping Secret Manager client initialization")
                return None
            
            self._client = secretmanager.SecretManagerServiceClient()
            logger.info(f"Secret Manager client connected to project: {self.project_id}")
        
        return self._client

    @lru_cache(maxsize=128)
    def get_secret(
        self, 
        secret_name: str, 
        version: str = "latest",
        default: Optional[str] = None
    ) -> str:
        """
        Retrieve secret from Google Cloud Secret Manager.
        
        Args:
            secret_name: Name of the secret (e.g., "A_DB_PASSWORD")
            version: Secret version (default: "latest")
            default: Fallback value if secret not found
        
        Returns:
            Secret value as string
        
        Raises:
            Exception: If secret not found and no default provided
        
        Note:
            In test environments (PYTEST_CURRENT_TEST set), returns default
            or empty string to avoid requiring GCP credentials.
        """
        # ✅ Handle test environments gracefully
        if self.client is None:
            logger.warning(f"Secret Manager client not available (test mode?), using default for: {secret_name}")
            if default is not None:
                return default
            return os.getenv(secret_name, "")  # Fallback to environment variable
        
        secret_path = f"projects/{self.project_id}/secrets/{secret_name}/versions/{version}"
        
        try:
            logger.debug(f"Fetching secret: {secret_name}")
            response = self.client.access_secret_version(request={"name": secret_path})
            secret_value = response.payload.data.decode("UTF-8")
            logger.info(f"Successfully retrieved secret: {secret_name}")
            return secret_value
            
        except exceptions.NotFound:
            logger.error(f"Secret not found: {secret_name}")
            if default is not None:
                logger.warning(f"Using default value for: {secret_name}")
                return default
            raise ValueError(f"Secret '{secret_name}' not found in project '{self.project_id}'")
            
        except exceptions.PermissionDenied:
            logger.error(f"Permission denied for secret: {secret_name}")
            raise PermissionError(f"No permission to access secret '{secret_name}'")
            
        except Exception as e:
            logger.error(f"Unexpected error fetching secret {secret_name}: {e}")
            if default is not None:
                logger.warning(f"Using default value due to error: {secret_name}")
                return default
            raise

    def clear_cache(self):
        """Clear the secrets cache"""
        self.get_secret.cache_clear()
        logger.info("Secrets cache cleared")

    def get_cache_info(self):
        """Get cache statistics"""
        return self.get_secret.cache_info()

# Global instance
secrets = SecretsManager()
