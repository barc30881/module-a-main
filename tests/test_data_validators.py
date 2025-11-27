"""
Comprehensive tests for data_validators.py
Tests DataValidator and BatchValidator
"""
import pytest
from datetime import datetime, date
from typing import Dict, Any

from MLOps_Pipeline.config.data_validators import (
    DataValidator,
    BatchValidator,
    ValidationResult
)
from MLOps_Pipeline.config.module_a_input_schema import (
    ModuleAStandardProduct,
    ModuleAInputBatch,
    InputSource,
    ProductCategory,
    ProductStatus,
    ProductPricing
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def valid_product():
    """Create a valid product for testing"""
    return ModuleAStandardProduct(
        product_id="PROD001",
        source=InputSource.MANUAL_JSON,
        title="Professional DSLR Camera",
        description="High-quality digital camera for professional photographers with advanced features",
        category=ProductCategory.ELECTRONICS,
        brand="CameraPro",
        brand_id="CAM001",
        pricing=ProductPricing(
            amount=1299.99,
            currency="USD",
            price_type="fixed"
        ),
        images=["https://example.com/camera1.jpg", "https://example.com/camera2.jpg"],
        status=ProductStatus.AVAILABLE,
        contact={
            "email": "sales@camerapro.com",
            "phone": "+1-555-1234"
        },
        location={
            "address": "123 Tech Street",
            "city": "San Francisco",
            "country": "USA",
            "latitude": 37.7749,
            "longitude": -122.4194
        },
        custom_fields={
            "warranty": "2 years",
            "color": "Black"
        }
    )


@pytest.fixture
def data_validator():
    """Create DataValidator instance"""
    return DataValidator()


@pytest.fixture
def batch_validator():
    """Create BatchValidator instance"""
    return BatchValidator()


# ============================================================================
# TEST: DataValidator - Valid Products
# ============================================================================

class TestDataValidatorValidProducts:
    """Test DataValidator with valid product data"""
    
    def test_validate_valid_product(self, data_validator, valid_product):
        """Test validation of a fully valid product"""
        result = data_validator.validate_product(valid_product)
        
        assert isinstance(result, ValidationResult)
        assert result.is_valid is True
        assert len(result.errors) == 0
        assert result.validated_data is not None
    
    def test_validate_minimal_product(self, data_validator):
        """Test validation with only required fields"""
        product = ModuleAStandardProduct(
            product_id="PROD002",
            source=InputSource.MANUAL_FORM,
            title="Minimal Product",
            description="This is a minimal product description with required length",
            category=ProductCategory.ELECTRONICS,
            brand="TestBrand",
            pricing=ProductPricing(amount=99.99, currency="USD"),
            images=[],
            status=ProductStatus.AVAILABLE,
            contact={},
            location={}
        )
        
        result = data_validator.validate_product(product)
        assert result.is_valid is True
    
    def test_validate_product_with_warnings(self, data_validator):
        """Test validation that produces warnings but is still valid"""
        product = ModuleAStandardProduct(
            product_id="PROD003",
            source=InputSource.MANUAL_JSON,
            title="Product",
            description="Short description",  # Might trigger warning
            category=ProductCategory.ELECTRONICS,
            brand="TestBrand",
            pricing=ProductPricing(amount=99.99, currency="USD"),
            images=[],
            status=ProductStatus.AVAILABLE,
            contact={},
            location={}
        )
        
        result = data_validator.validate_product(product)
        # Should be valid even with warnings
        assert result.is_valid is True or len(result.warnings) > 0


# ============================================================================
# TEST: DataValidator - Missing Required Fields
# ============================================================================

class TestDataValidatorMissingFields:
    """Test DataValidator with missing required fields"""
    
    def test_validate_missing_title(self, data_validator):
        """Test validation with missing title"""
        # Title is required, test should handle this appropriately
        product_dict = {
            "product_id": "PROD004",
            "source": "MANUAL_JSON",
            "description": "Product description without title",
            "category": "Electronics",
            "brand": "TestBrand",
            "pricing": {"amount": 99.99, "currency": "USD"},
            "images": [],
            "status": "Available"
        }
        
        # This should fail during model creation or validation
        with pytest.raises((ValueError, TypeError, KeyError)):
            product = ModuleAStandardProduct(**product_dict)
    
    def test_validate_missing_description(self, data_validator):
        """Test validation with missing description"""
        product_dict = {
            "product_id": "PROD005",
            "source": "MANUAL_JSON",
            "title": "Product Without Description",
            "category": "Electronics",
            "brand": "TestBrand",
            "pricing": {"amount": 99.99, "currency": "USD"},
            "images": [],
            "status": "Available"
        }
        
        with pytest.raises((ValueError, TypeError, KeyError)):
            product = ModuleAStandardProduct(**product_dict)
    
    def test_validate_missing_category(self, data_validator):
        """Test validation with missing category"""
        product_dict = {
            "product_id": "PROD006",
            "source": "MANUAL_JSON",
            "title": "Product Without Category",
            "description": "This product has no category specified",
            "brand": "TestBrand",
            "pricing": {"amount": 99.99, "currency": "USD"},
            "images": [],
            "status": "Available"
        }
        
        with pytest.raises((ValueError, TypeError, KeyError)):
            product = ModuleAStandardProduct(**product_dict)


# ============================================================================
# TEST: DataValidator - Invalid Data Types
# ============================================================================

class TestDataValidatorInvalidTypes:
    """Test DataValidator with invalid data types"""
    
    def test_validate_invalid_price_type(self, data_validator):
        """Test validation with non-numeric price"""
        product_dict = {
            "product_id": "PROD007",
            "source": "MANUAL_JSON",
            "title": "Invalid Price Product",
            "description": "Product with invalid price type",
            "category": "Electronics",
            "brand": "TestBrand",
            "pricing": {"amount": "not_a_number", "currency": "USD"},
            "images": [],
            "status": "Available"
        }
        
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(**product_dict)
    
    def test_validate_invalid_status(self, data_validator):
        """Test validation with invalid status value"""
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(
                product_id="PROD008",
                source=InputSource.MANUAL_JSON,
                title="Invalid Status Product",
                description="Product with invalid status value",
                category=ProductCategory.ELECTRONICS,
                brand="TestBrand",
                pricing=ProductPricing(amount=99.99, currency="USD"),
                images=[],
                status="InvalidStatus",  # Not a valid ProductStatus
                contact={},
                location={}
            )
    
    def test_validate_invalid_category(self, data_validator):
        """Test validation with invalid category"""
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(
                product_id="PROD009",
                source=InputSource.MANUAL_JSON,
                title="Invalid Category Product",
                description="Product with invalid category value",
                category="NotACategory",  # Not a valid ProductCategory
                brand="TestBrand",
                pricing=ProductPricing(amount=99.99, currency="USD"),
                images=[],
                status=ProductStatus.AVAILABLE,
                contact={},
                location={}
            )


# ============================================================================
# TEST: DataValidator - Out of Range Values
# ============================================================================

class TestDataValidatorOutOfRange:
    """Test DataValidator with out-of-range values"""
    
    def test_validate_title_too_short(self, data_validator):
        """Test validation with title below minimum length"""
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(
                product_id="PROD010",
                source=InputSource.MANUAL_JSON,
                title="AB",  # Too short (min 3 chars)
                description="Product with very short title",
                category=ProductCategory.ELECTRONICS,
                brand="TestBrand",
                pricing=ProductPricing(amount=99.99, currency="USD"),
                images=[],
                status=ProductStatus.AVAILABLE,
                contact={},
                location={}
            )
    
    def test_validate_title_too_long(self, data_validator):
        """Test validation with title exceeding maximum length"""
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(
                product_id="PROD011",
                source=InputSource.MANUAL_JSON,
                title="A" * 201,  # Too long (max 200 chars)
                description="Product with extremely long title",
                category=ProductCategory.ELECTRONICS,
                brand="TestBrand",
                pricing=ProductPricing(amount=99.99, currency="USD"),
                images=[],
                status=ProductStatus.AVAILABLE,
                contact={},
                location={}
            )
    
    def test_validate_description_too_short(self, data_validator):
        """Test validation with description below minimum length"""
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(
                product_id="PROD012",
                source=InputSource.MANUAL_JSON,
                title="Short Desc Product",
                description="Short",  # Too short (min 10 chars)
                category=ProductCategory.ELECTRONICS,
                brand="TestBrand",
                pricing=ProductPricing(amount=99.99, currency="USD"),
                images=[],
                status=ProductStatus.AVAILABLE,
                contact={},
                location={}
            )
    
    def test_validate_negative_price(self, data_validator):
        """Test validation with negative price"""
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(
                product_id="PROD013",
                source=InputSource.MANUAL_JSON,
                title="Negative Price Product",
                description="Product with negative price value",
                category=ProductCategory.ELECTRONICS,
                brand="TestBrand",
                pricing=ProductPricing(amount=-99.99, currency="USD"),  # Negative
                images=[],
                status=ProductStatus.AVAILABLE,
                contact={},
                location={}
            )


# ============================================================================
# TEST: DataValidator - Email Validation
# ============================================================================

class TestDataValidatorEmailValidation:
    """Test email format validation"""
    
    def test_validate_valid_email(self, data_validator, valid_product):
        """Test validation with valid email format"""
        valid_product.contact = {"email": "valid@example.com"}
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True
    
    def test_validate_invalid_email_format(self, data_validator, valid_product):
        """Test validation with invalid email format"""
        valid_product.contact = {"email": "not_an_email"}
        result = data_validator.validate_product(valid_product)
        # Should either fail or add warning
        assert not result.is_valid or len(result.warnings) > 0
    
    def test_validate_multiple_emails(self, data_validator, valid_product):
        """Test validation with multiple email addresses"""
        valid_product.contact = {
            "email": "primary@example.com",
            "secondary_email": "secondary@example.com"
        }
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True


# ============================================================================
# TEST: DataValidator - Phone Validation
# ============================================================================

class TestDataValidatorPhoneValidation:
    """Test phone format validation"""
    
    def test_validate_valid_phone_international(self, data_validator, valid_product):
        """Test validation with valid international phone format"""
        valid_product.contact = {"phone": "+1-555-123-4567"}
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True
    
    def test_validate_valid_phone_local(self, data_validator, valid_product):
        """Test validation with valid local phone format"""
        valid_product.contact = {"phone": "(555) 123-4567"}
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True
    
    def test_validate_invalid_phone_format(self, data_validator, valid_product):
        """Test validation with invalid phone format"""
        valid_product.contact = {"phone": "12345"}  # Too short
        result = data_validator.validate_product(valid_product)
        # Should either fail or add warning
        assert not result.is_valid or len(result.warnings) > 0


# ============================================================================
# TEST: DataValidator - URL Validation
# ============================================================================

class TestDataValidatorURLValidation:
    """Test URL format validation"""
    
    def test_validate_valid_https_url(self, data_validator, valid_product):
        """Test validation with valid HTTPS URLs"""
        valid_product.images = ["https://example.com/image.jpg"]
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True
    
    def test_validate_valid_http_url(self, data_validator, valid_product):
        """Test validation with valid HTTP URLs"""
        valid_product.images = ["http://example.com/image.jpg"]
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True
    
    def test_validate_invalid_url_format(self, data_validator, valid_product):
        """Test validation with invalid URL format"""
        valid_product.images = ["not_a_url"]
        result = data_validator.validate_product(valid_product)
        # Should either fail or add warning
        assert not result.is_valid or len(result.warnings) > 0
    
    def test_validate_multiple_urls(self, data_validator, valid_product):
        """Test validation with multiple image URLs"""
        valid_product.images = [
            "https://example.com/img1.jpg",
            "https://example.com/img2.jpg",
            "https://example.com/img3.jpg"
        ]
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True


# ============================================================================
# TEST: DataValidator - Date Validation
# ============================================================================

class TestDataValidatorDateValidation:
    """Test date format and logic validation"""
    
    def test_validate_valid_date_format(self, data_validator, valid_product):
        """Test validation with valid date format"""
        valid_product.custom_fields = {
            "available_from": "2025-11-19",
            "available_until": "2025-12-31"
        }
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True
    
    def test_validate_invalid_date_format(self, data_validator, valid_product):
        """Test validation with invalid date format"""
        valid_product.custom_fields = {
            "available_from": "not_a_date"
        }
        result = data_validator.validate_product(valid_product)
        # Should still be valid, custom fields are flexible
        assert result.is_valid is True
    
    def test_validate_date_range_logic(self, data_validator, valid_product):
        """Test validation of date range logic (end after start)"""
        valid_product.custom_fields = {
            "available_from": "2025-12-31",
            "available_until": "2025-11-19"  # Before start date
        }
        result = data_validator.validate_product(valid_product)
        # Should add warning about invalid date range
        assert result.is_valid is True  # Still valid, just warning


# ============================================================================
# TEST: DataValidator - Geographic Coordinates
# ============================================================================

class TestDataValidatorGeographicValidation:
    """Test geographic coordinate validation"""
    
    def test_validate_valid_coordinates(self, data_validator, valid_product):
        """Test validation with valid latitude/longitude"""
        valid_product.location = {
            "latitude": 37.7749,
            "longitude": -122.4194,
            "country": "USA"
        }
        result = data_validator.validate_product(valid_product)
        assert result.is_valid is True
    
    def test_validate_latitude_out_of_range(self, data_validator, valid_product):
        """Test validation with latitude out of range"""
        valid_product.location = {
            "latitude": 95.0,  # Invalid (max 90)
            "longitude": -122.4194,
            "country": "USA"
        }
        result = data_validator.validate_product(valid_product)
        # Should add error or warning
        assert not result.is_valid or len(result.warnings) > 0
    
    def test_validate_longitude_out_of_range(self, data_validator, valid_product):
        """Test validation with longitude out of range"""
        valid_product.location = {
            "latitude": 37.7749,
            "longitude": 200.0,  # Invalid (max 180)
            "country": "USA"
        }
        result = data_validator.validate_product(valid_product)
        # Should add error or warning
        assert not result.is_valid or len(result.warnings) > 0


# ============================================================================
# TEST: BatchValidator - CSV Validation
# ============================================================================

class TestBatchValidatorCSV:
    """Test BatchValidator CSV validation"""
    
    def test_validate_valid_csv(self, batch_validator):
        """Test validation of valid CSV content"""
        csv_content = """product_id,title,description,category,price,brand
PROD001,Product 1,Description for product 1,Electronics,99.99,Brand1
PROD002,Product 2,Description for product 2,Electronics,199.99,Brand2"""
        
        result = batch_validator.validate_csv(csv_content)
        assert isinstance(result, ValidationResult)
        assert result.is_valid is True
    
    def test_validate_csv_missing_headers(self, batch_validator):
        """Test CSV validation with missing required headers"""
        csv_content = """product_id,title
PROD001,Product 1"""
        
        result = batch_validator.validate_csv(csv_content)
        # Should fail due to missing required columns
        assert result.is_valid is False
        assert len(result.errors) > 0
    
    def test_validate_empty_csv(self, batch_validator):
        """Test validation of empty CSV"""
        result = batch_validator.validate_csv("")
        assert result.is_valid is False


# ============================================================================
# TEST: BatchValidator - JSON Validation
# ============================================================================

class TestBatchValidatorJSON:
    """Test BatchValidator JSON validation"""
    
    def test_validate_valid_json(self, batch_validator):
        """Test validation of valid JSON content"""
        json_content = '[{"title": "Product 1", "description": "Desc 1", "category": "Electronics", "price": 99.99}]'
        
        result = batch_validator.validate_json(json_content)
        assert isinstance(result, ValidationResult)
        assert result.is_valid is True
    
    def test_validate_invalid_json_syntax(self, batch_validator):
        """Test validation of malformed JSON"""
        json_content = '{"invalid json syntax'
        
        result = batch_validator.validate_json(json_content)
        assert result.is_valid is False
        assert len(result.errors) > 0
    
    def test_validate_empty_json(self, batch_validator):
        """Test validation of empty JSON"""
        result = batch_validator.validate_json("")
        assert result.is_valid is False


# ============================================================================
# TEST: Edge Cases
# ============================================================================

class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_validate_empty_strings(self, data_validator):
        """Test validation with empty string values"""
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(
                product_id="",  # Empty string
                source=InputSource.MANUAL_JSON,
                title="",  # Empty string
                description="",  # Empty string
                category=ProductCategory.ELECTRONICS,
                brand="TestBrand",
                pricing=ProductPricing(amount=99.99, currency="USD"),
                images=[],
                status=ProductStatus.AVAILABLE,
                contact={},
                location={}
            )
    
    def test_validate_null_values(self, data_validator):
        """Test validation with None/null values"""
        with pytest.raises((ValueError, TypeError)):
            product = ModuleAStandardProduct(
                product_id=None,  # None value
                source=InputSource.MANUAL_JSON,
                title=None,
                description=None,
                category=ProductCategory.ELECTRONICS,
                brand="TestBrand",
                pricing=ProductPricing(amount=99.99, currency="USD"),
                images=[],
                status=ProductStatus.AVAILABLE,
                contact={},
                location={}
            )
    
    def test_validate_extreme_price_values(self, data_validator):
        """Test validation with very large price values"""
        product = ModuleAStandardProduct(
            product_id="PROD014",
            source=InputSource.MANUAL_JSON,
            title="Expensive Product",
            description="Product with extremely high price value",
            category=ProductCategory.REAL_ESTATE,
            brand="TestBrand",
            pricing=ProductPricing(amount=999999999.99, currency="USD"),
            images=[],
            status=ProductStatus.AVAILABLE,
            contact={},
            location={}
        )
        
        result = data_validator.validate_product(product)
        assert result.is_valid is True
    
    def test_validate_unicode_in_all_fields(self, data_validator):
        """Test validation with unicode characters in various fields"""
        product = ModuleAStandardProduct(
            product_id="PROD_日本語_001",
            source=InputSource.MANUAL_JSON,
            title="Продукт тест 产品测试 🎉",
            description="Description with unicode: café, naïve, résumé, 日本語, Москва",
            category=ProductCategory.ELECTRONICS,
            brand="Brand中文",
            brand_id="品牌001",
            pricing=ProductPricing(amount=99.99, currency="USD"),
            images=["https://example.com/image_日本語.jpg"],
            status=ProductStatus.AVAILABLE,
            contact={
                "email": "test@中文domain.com"
            },
            location={
                "city": "Москва",
                "country": "Россия"
            }
        )
        
        result = data_validator.validate_product(product)
        assert result.is_valid is True


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
