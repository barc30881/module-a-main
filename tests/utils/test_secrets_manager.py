import pytest
from MLOps_Pipeline.utils.secrets_manager import SecretsManager

class TestSecretsManager:
    """Test Secret Manager integration"""
    
    def test_get_secret_success(self):
        """Test successful secret retrieval"""
        secrets = SecretsManager()
        secret = secrets.get_secret("A_DB_PASSWORD")
        assert secret is not None
        assert len(secret) > 0
        assert isinstance(secret, str)
    
    def test_get_secret_caching(self):
        """Test that secrets are cached"""
        secrets = SecretsManager()
        # First call
        secret1 = secrets.get_secret("A_DB_PASSWORD")
        # Second call should be cached
        secret2 = secrets.get_secret("A_DB_PASSWORD")
        assert secret1 == secret2
    
    def test_get_nonexistent_secret_raises_error(self):
        """Test handling of non-existent secret"""
        secrets = SecretsManager()
        with pytest.raises(Exception):
            secrets.get_secret("NONEXISTENT_SECRET_THAT_SHOULD_NOT_EXIST")
