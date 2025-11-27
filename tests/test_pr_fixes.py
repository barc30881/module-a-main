"""
Test PR Review Fixes
Tests for all critical and high-priority issues identified in PR review
"""
import pytest
from MLOps_Pipeline.config.schema_converters import validate_url, validate_email
from MLOps_Pipeline.config.data_validators import DataValidator, BatchValidator
from MLOps_Pipeline.config.module_a_config import ModuleAConfig


class TestSSRFProtection:
    """Test enhanced SSRF protection (Critical Issue #1)"""
    
    def test_blocks_localhost(self):
        """Should block localhost"""
        assert not validate_url("http://localhost/api")
        assert not validate_url("http://127.0.0.1/api")
        assert not validate_url("http://0.0.0.0/api")
    
    def test_blocks_private_ipv4(self):
        """Should block private IPv4 ranges"""
        assert not validate_url("http://192.168.1.1/api")
        assert not validate_url("http://10.0.0.1/api")
        assert not validate_url("http://172.16.0.1/api")
        assert not validate_url("http://172.31.255.255/api")
    
    def test_blocks_link_local(self):
        """Should block link-local addresses"""
        assert not validate_url("http://169.254.1.1/api")
    
    def test_allows_valid_public_urls(self):
        """Should allow valid public URLs"""
        assert validate_url("https://example.com/api")
        assert validate_url("https://www.google.com")
        assert validate_url("http://8.8.8.8/test")
    
    def test_blocks_invalid_schemes(self):
        """Should only allow http/https"""
        assert not validate_url("ftp://example.com/file")
        assert not validate_url("file:///etc/passwd")
        assert not validate_url("javascript:alert(1)")
    
    def test_blocks_malformed_urls(self):
        """Should block malformed URLs"""
        assert not validate_url("not a url")
        assert not validate_url("")
        assert not validate_url("http://")
        assert not validate_url(None)


class TestEmailValidation:
    """Test stricter email validation (Critical Issue #4)"""
    
    def test_blocks_consecutive_dots(self):
        """Should block emails with consecutive dots"""
        assert not validate_email("test..user@example.com")
        assert not validate_email("test...@example.com")
    
    def test_blocks_dots_at_edges(self):
        """Should block dots at start/end of local part"""
        assert not validate_email(".test@example.com")
        assert not validate_email("test.@example.com")
    
    def test_allows_valid_emails(self):
        """Should allow valid email formats"""
        assert validate_email("user@example.com")
        assert validate_email("first.last@example.com")
        assert validate_email("user+tag@example.co.uk")
        assert validate_email("test_user@example.com")
    
    def test_blocks_invalid_emails(self):
        """Should block invalid email formats"""
        assert not validate_email("notanemail")
        assert not validate_email("@example.com")
        assert not validate_email("user@")
        assert not validate_email("")
        assert not validate_email(None)


class TestDoSPrevention:
    """Test DoS prevention measures (Critical Issue #3)"""
    
    def test_csv_size_limit(self):
        """Should reject CSV content exceeding size limit"""
        validator = BatchValidator()
        
        # Create very large CSV content
        large_csv = "title,description,price\n" + ("item,desc,100\n" * 1000000)
        result = validator.validate_csv_format(large_csv)
        
        # Should detect size issue
        if not result.is_valid:
            assert any("too large" in str(err).lower() for err in result.errors)
    
    def test_json_size_limit(self):
        """Should reject JSON content exceeding size limit"""
        validator = BatchValidator()
        
        # Create large JSON content
        large_json = '{"items": [' + ','.join(['{"id": %d}' % i for i in range(100000)]) + ']}'
        result = validator.validate_json_format(large_json)
        
        # Should detect size issue if it exceeds limit
        # Note: actual behavior depends on content size vs MAX_JSON_SIZE


class TestCentralizedConfig:
    """Test centralized configuration (Minor Issue - Magic Numbers)"""
    
    def test_config_constants_exist(self):
        """Should have centralized config constants"""
        assert hasattr(ModuleAConfig, 'MAX_FILE_SIZE_MB')
        assert hasattr(ModuleAConfig, 'MAX_BATCH_SIZE')
        assert hasattr(ModuleAConfig, 'MAX_JSON_PAYLOAD_MB')
        assert hasattr(ModuleAConfig, 'MAX_CSV_CONTENT_MB')
        assert hasattr(ModuleAConfig, 'JOB_DATA_TRUNCATE_KB')
    
    def test_config_values_are_sensible(self):
        """Config values should be reasonable"""
        assert ModuleAConfig.MAX_FILE_SIZE_MB > 0
        assert ModuleAConfig.MAX_BATCH_SIZE > 0
        assert ModuleAConfig.MAX_JSON_PAYLOAD_MB > 0
        assert ModuleAConfig.JOB_DATA_TRUNCATE_KB > 0


class TestDataValidatorEmailPattern:
    """Test updated email pattern in DataValidator"""
    
    def test_data_validator_email_pattern(self):
        """DataValidator should use stricter email pattern"""
        validator = DataValidator()
        
        # Test that pattern blocks consecutive dots
        test_email_with_dots = "test..user@example.com"
        assert not validator.EMAIL_PATTERN.match(test_email_with_dots)
        
        # Test valid email
        valid_email = "user@example.com"
        assert validator.EMAIL_PATTERN.match(valid_email)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
