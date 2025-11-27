import os
import pytest
from app.core.config import Settings

class TestSettingsWithSecretManager:
    """Test Settings with Secret Manager"""
    
    def test_production_uses_secret_manager(self, monkeypatch):
        """Test that production env uses Secret Manager"""
        monkeypatch.setenv("USE_SECRET_MANAGER", "true")
        monkeypatch.setenv("ENVIRONMENT", "production")
        
        settings = Settings()
        # Should fetch from Secret Manager
        api_key = settings.OPENAI_API_KEY
        assert api_key is not None
    
    def test_development_uses_env_vars(self, monkeypatch):
        """Test that development uses .env"""
        monkeypatch.setenv("USE_SECRET_MANAGER", "false")
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        
        settings = Settings()
        assert settings.OPENAI_API_KEY == "test-key"