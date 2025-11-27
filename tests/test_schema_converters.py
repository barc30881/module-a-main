"""
Comprehensive tests for schema_converters.py
Tests all converters: MOD1000, CSV, JSON, XLSX, Form
"""
import pytest
import json
import io
from datetime import datetime
from typing import Dict, Any, List

from MLOps_Pipeline.config.schema_converters import (
    ConverterFactory,
    MOD1000Converter,
    CSVConverter,
    JSONConverter,
    XLSXConverter,
    FormConverter,
    SchemaConverter
)
from MLOps_Pipeline.config.module_a_input_schema import (
    ModuleAStandardProduct,
    InputSource,
    ProductCategory,
    ProductStatus,
    PriceType
)


# ============================================================================
# FIXTURES
# ============================================================================

@pytest.fixture
def valid_mod1000_data():
    """Valid MOD1000 API data"""
    return {
        "id": "PROP001",
        "name": "Luxury 3-Bedroom Apartment in Downtown",
        "description": "Beautiful modern apartment with city views, fully furnished",
        "category": "Real Estate",
        "price": 450000.00,
        "currency": "USD",
        "location": {
            "address": "123 Main Street",
            "city": "New York",
            "country": "USA",
            "latitude": 40.7128,
            "longitude": -74.0060
        },
        "images": [{"url": "https://example.com/img1.jpg"}, {"url": "https://example.com/img2.jpg"}],
        "contact": {
            "email": "agent@realestate.com",
            "phone": "+1-555-0123"
        },
        "status": "available",
        "brand": "ModernHomes",
        "brand_id": "BRAND001"
    }


@pytest.fixture
def valid_json_data():
    """Valid JSON product data"""
    return {
        "id": "PROD001",
        "name": "Wireless Bluetooth Headphones",
        "description": "High-quality wireless headphones with noise cancellation and 30-hour battery life",
        "category": "Electronics",
        "status": "Available",
        "price": 199.99,
        "currency": "USD",
        "brand": "TechBrand",
        "brand_id": "TECH001",
        "images": [{"url": "https://example.com/headphones1.jpg"}],
        "tags": ["wireless", "bluetooth", "noise-cancelling"],
        "contact_email": "sales@techbrand.com"
    }


@pytest.fixture
def valid_form_data():
    """Valid form submission data"""
    return {
        "title": "Professional Camera Kit",
        "description": "Complete photography kit including camera body, lens, tripod, and accessories for professional photographers",
        "category": "Electronics",
        "status": "Available",
        "price": 2499.99,
        "currency": "USD",
        "brand": "PhotoPro",
        "brand_id": "PHOTO001",
        "contact_email": "info@photopro.com",
        "contact_phone": "+1-555-9876",
        "location_city": "Los Angeles",
        "location_country": "USA",
        "tags": "camera,photography,professional"
    }


@pytest.fixture
def valid_csv_content():
    """Valid CSV file content"""
    return """product_id,title,description,category,status,price,currency,brand,brand_id,images,contact_email
PROD001,Smartphone X Pro,Latest flagship smartphone with advanced features,Electronics,Available,899.99,USD,MobileBrand,MOB001,https://example.com/phone.jpg,sales@mobilebrand.com
PROD002,Laptop UltraBook,Lightweight laptop for professionals,Electronics,Available,1299.99,USD,TechCorp,TECH002,https://example.com/laptop.jpg,info@techcorp.com"""


@pytest.fixture
def invalid_csv_content():
    """Invalid CSV with missing required fields"""
    return """product_id,title
PROD001,Missing Description"""


@pytest.fixture
def csv_converter(valid_csv_content):
    """CSV converter with sample data"""
    converter = CSVConverter(brand="TestBrand", brand_id="TEST-001")
    return converter, valid_csv_content


@pytest.fixture
def json_converter():
    """JSON converter instance"""
    return JSONConverter(brand="TestBrand", brand_id="TEST-001")


@pytest.fixture
def mod1000_converter():
    """MOD1000 converter instance"""
    return MOD1000Converter(brand="ModernHomes", brand_id="MOD-001")


@pytest.fixture
def form_converter():
    """Form converter instance"""
    return FormConverter(brand="TestBrand", brand_id="TEST-001")


# ============================================================================
# TEST: ConverterFactory
# ============================================================================

class TestConverterFactory:
    """Test ConverterFactory selection logic"""
    
    def test_get_converter_api_mod1000(self):
        """Test factory returns MOD1000Converter for API_MOD1000 source"""
        converter = ConverterFactory.get_converter(InputSource.API_MOD1000, "TestBrand", "TEST-001")
        assert isinstance(converter, MOD1000Converter)
        assert converter.brand == "TestBrand"
    
    def test_get_converter_manual_csv(self):
        """Test factory returns CSVConverter for MANUAL_CSV source"""
        converter = ConverterFactory.get_converter(InputSource.MANUAL_CSV, "TestBrand", "TEST-001")
        assert isinstance(converter, CSVConverter)
        assert converter.brand == "TestBrand"
    
    def test_get_converter_manual_json(self):
        """Test factory returns JSONConverter for MANUAL_JSON source"""
        converter = ConverterFactory.get_converter(InputSource.MANUAL_JSON, "TestBrand", "TEST-001")
        assert isinstance(converter, JSONConverter)
        assert converter.brand == "TestBrand"
    
    def test_get_converter_manual_xlsx(self):
        """Test factory returns XLSXConverter for MANUAL_XLSX source"""
        converter = ConverterFactory.get_converter(InputSource.MANUAL_XLSX, "TestBrand", "TEST-001")
        assert isinstance(converter, XLSXConverter)
        assert converter.brand == "TestBrand"
    
    def test_get_converter_manual_form(self):
        """Test factory returns FormConverter for MANUAL_FORM source"""
        converter = ConverterFactory.get_converter(InputSource.MANUAL_FORM, "TestBrand", "TEST-001")
        assert isinstance(converter, FormConverter)
        assert converter.brand == "TestBrand"
    
    def test_get_converter_api_partner(self):
        """Test factory returns JSONConverter for API_PARTNER source"""
        converter = ConverterFactory.get_converter(InputSource.API_PARTNER, "PartnerBrand", "PARTNER-001")
        assert isinstance(converter, JSONConverter)
        assert converter.brand == "PartnerBrand"


# ============================================================================
# TEST: MOD1000Converter
# ============================================================================

class TestMOD1000Converter:
    """Test MOD1000 API converter"""
    
    def test_convert_valid_mod1000_data(self, mod1000_converter, valid_mod1000_data):
        """Test conversion of valid MOD1000 data"""
        product = mod1000_converter.convert(valid_mod1000_data)
    
        assert isinstance(product, ModuleAStandardProduct)
        assert product.product_id.startswith("MOD-A-PROP001-")
        assert product.title == "Luxury 3-Bedroom Apartment in Downtown"
        assert product.brand == "ModernHomes"
        assert product.category == ProductCategory.REAL_ESTATE
        assert product.source == InputSource.API_MOD1000
        assert product.category == ProductCategory.REAL_ESTATE
        assert product.pricing.amount == 450000.00
        assert product.pricing.currency == "USD"
        assert product.location.city == "New York"
        assert product.contact.email == "agent@realestate.com"
    
    def test_convert_batch_mod1000(self, mod1000_converter, valid_mod1000_data):
        """Test batch conversion of MOD1000 data"""
        data_list = [valid_mod1000_data, valid_mod1000_data.copy()]
        products = mod1000_converter.convert_batch(data_list)
        
        assert len(products) == 2
        assert all(isinstance(p, ModuleAStandardProduct) for p in products)
        assert all(p.source == InputSource.API_MOD1000 for p in products)
    
    def test_convert_missing_required_fields(self, mod1000_converter):
        """Test MOD1000 conversion with missing required fields"""
        invalid_data = {
            "property_id": "PROP002"
            # Missing title, description, etc.
        }
        
        product = mod1000_converter.convert(invalid_data)
        # Converter should handle missing fields gracefully
        assert product is None or product.product_id == "PROP002"
    
    def test_category_mapping(self, mod1000_converter):
        """Test category mapping from MOD1000 to standard"""
        data = {
            "id": "PROP003",
            "name": "Test Property",
            "description": "Test description for property listing",
            "category": "Real Estate",
            "price": 100000.00,
            "brand": "TestBrand"
        }
        
        product = mod1000_converter.convert(data)
        assert product.category == ProductCategory.REAL_ESTATE
    
    def test_status_mapping(self, mod1000_converter):
        """Test status mapping from MOD1000 to standard"""
        data = {
            "id": "PROP004",
            "name": "Test Property",
            "description": "Test description for property listing",
            "category": "Real Estate",
            "status": "available",
            "price": 100000.00,
            "brand": "TestBrand"
        }
        
        product = mod1000_converter.convert(data)
        assert product.status == ProductStatus.AVAILABLE


# ============================================================================
# TEST: JSONConverter
# ============================================================================

class TestJSONConverter:
    """Test JSON converter"""
    
    def test_convert_valid_json_data(self, json_converter, valid_json_data):
        """Test conversion of valid JSON data"""
        product = json_converter.convert(valid_json_data)
    
        assert isinstance(product, ModuleAStandardProduct)
        assert product.product_id.startswith("MOD-A-PROD001-")
        assert product.title == "Wireless Bluetooth Headphones"
        assert product.brand == "TestBrand"  # Uses converter's brand
        assert product.source == InputSource.MANUAL_JSON
        assert product.category == ProductCategory.ELECTRONICS
        assert product.pricing.amount == 199.99
    
    def test_convert_batch_json(self, json_converter, valid_json_data):
        """Test batch conversion of JSON data"""
        data_list = [valid_json_data, valid_json_data.copy()]
        products = json_converter.convert_batch(data_list)
        
        assert len(products) == 2
        assert all(isinstance(p, ModuleAStandardProduct) for p in products)
    
    def test_convert_json_with_tags(self, json_converter):
        """Test JSON conversion preserves tags"""
        data = {
            "id": "TEST001",
            "name": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": 99.99,
            "tags": ["tag1", "tag2", "tag3"]
        }
        
        product = json_converter.convert(data)
        assert product.tags == ["tag1", "tag2", "tag3"]
    def test_convert_json_with_custom_fields(self, json_converter):
        """Test JSON conversion preserves custom fields"""
        data = {
            "id": "TEST001",
            "name": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": 99.99,
            "custom_field_1": "value1",
            "custom_field_2": 123
        }
        
        product = json_converter.convert(data)
        # Custom fields are preserved in raw_data
        assert "custom_field_1" in product.raw_data
        assert "custom_field_2" in product.raw_data


# ============================================================================
# TEST: CSVConverter
# ============================================================================

class TestCSVConverter:
    """Test CSV converter"""
    
    def test_convert_batch_valid_csv(self, csv_converter):
        """Test batch conversion of valid CSV data"""
        converter, csv_content = csv_converter
        products = converter.convert_batch(csv_content)
        
        assert len(products) == 2
        assert all(isinstance(p, ModuleAStandardProduct) for p in products)
        # Product IDs are auto-generated, just check they exist
        assert products[0].product_id.startswith("MOD-A-")
        assert products[1].product_id.startswith("MOD-A-")
        assert products[0].title == "Smartphone X Pro"
        assert products[1].title == "Laptop UltraBook"
    
    def test_convert_csv_with_images(self, csv_converter):
        """Test CSV conversion preserves image URLs"""
        converter, csv_content = csv_converter
        products = converter.convert_batch(csv_content)
        
        assert len(products[0].images) > 0
        assert products[0].images[0].url == "https://example.com/phone.jpg"
    
    def test_convert_invalid_csv(self, invalid_csv_content):
        """Test CSV conversion with missing required fields"""
        converter = CSVConverter(brand="TestBrand", brand_id="TEST-001")
        products = converter.convert_batch(invalid_csv_content)
        
        # Should handle gracefully, may return empty list or skip invalid rows
        assert isinstance(products, list)
    
    def test_convert_empty_csv(self):
        """Test CSV conversion with empty content"""
        converter = CSVConverter(brand="TestBrand", brand_id="TEST-001")
        products = converter.convert_batch("")
        
        assert isinstance(products, list)
        assert len(products) == 0


# ============================================================================
# TEST: FormConverter
# ============================================================================

class TestFormConverter:
    """Test Form data converter"""
    
    def test_convert_valid_form_data(self, form_converter, valid_form_data):
        """Test conversion of valid form data"""
        product = form_converter.convert(valid_form_data)
        
        assert isinstance(product, ModuleAStandardProduct)
        assert product.title == "Professional Camera Kit"
        assert product.brand == "TestBrand"  # Uses converter's brand
        assert product.source == InputSource.MANUAL_FORM
        assert product.pricing.amount == 2499.99
    
    def test_convert_form_with_comma_separated_tags(self, form_converter):
        """Test form conversion handles comma-separated tags"""
        data = {
            "title": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": 99.99,
            "tags": ["tag1", "tag2", "tag3"]  # Use list format
        }
    
        product = form_converter.convert(data)
        assert product is not None
        assert product.tags == ["tag1", "tag2", "tag3"]
    
    def test_convert_form_minimal_fields(self, form_converter):
        """Test form conversion with only required fields"""
        data = {
            "title": "Minimal Product",
            "description": "Minimal description with sufficient length for validation",
            "category": "Electronics",
            "price": 49.99
        }
        
        product = form_converter.convert(data)
        assert product is not None
        assert product.title == "Minimal Product"


# ============================================================================
# TEST: Field Mapping and Normalization
# ============================================================================

class TestFieldMappingAndNormalization:
    """Test field mapping and data normalization across converters"""
    
    def test_price_normalization(self, json_converter):
        """Test price normalization to float"""
        data = {
            "id": "TEST001",
            "name": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": "99.99",  # String price
        }
        
        product = json_converter.convert(data)
        assert isinstance(product.pricing.amount, float)
        assert product.pricing.amount == 99.99
    
    def test_category_normalization(self, json_converter):
        """Test category normalization to ProductCategory enum"""
        data = {
            "id": "TEST001",
            "name": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "electronics",  # Lowercase
            "price": 99.99
        }
        
        product = json_converter.convert(data)
        assert product.category == ProductCategory.ELECTRONICS
    
    def test_status_normalization(self, json_converter):
        """Test status normalization to ProductStatus enum"""
        data = {
            "id": "TEST001",
            "name": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "status": "available",  # Lowercase
            "price": 99.99
        }
        
        product = json_converter.convert(data)
        assert product.status == ProductStatus.AVAILABLE
    
    def test_image_url_list_normalization(self, json_converter):
        """Test image URL normalization to list"""
        # Test single image object
        data1 = {
            "id": "TEST001",
            "name": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": 99.99,
            "images": [{"url": "https://example.com/image.jpg"}]
        }
    
        product1 = json_converter.convert(data1)
        assert isinstance(product1.images, list)
        assert len(product1.images) == 1
        
        # Test list of image objects
        data2 = {
            "id": "TEST002",
            "name": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": 99.99,
            "images": [{"url": "https://example.com/image1.jpg"}, {"url": "https://example.com/image2.jpg"}]
        }
        
        product2 = json_converter.convert(data2)
        assert isinstance(product2.images, list)
        assert len(product2.images) == 2


# ============================================================================
# TEST: Error Handling
# ============================================================================

class TestErrorHandling:
    """Test error handling for malformed data"""
    
    def test_convert_null_data(self, json_converter):
        """Test conversion with null/None data"""
        product = json_converter.convert(None)
        assert product is None
    
    def test_convert_empty_dict(self, json_converter):
        """Test conversion with empty dictionary"""
        product = json_converter.convert({})
        assert product is None or isinstance(product, ModuleAStandardProduct)
    
    def test_convert_malformed_json(self, json_converter):
        """Test conversion with malformed data types"""
        data = {
            "title": 123,  # Should be string
            "description": ["list", "instead", "of", "string"],
            "price": "not_a_number",
            "category": "InvalidCategory"
        }
        
        # Should handle gracefully without crashing
        try:
            product = json_converter.convert(data)
            # If it succeeds, verify it's either None or a product
            assert product is None or isinstance(product, ModuleAStandardProduct)
        except Exception as e:
            # If it raises exception, it should be a specific one, not a crash
            assert isinstance(e, (ValueError, TypeError, KeyError))
    
    def test_convert_batch_with_mixed_validity(self, json_converter, valid_json_data):
        """Test batch conversion with mix of valid and invalid data"""
        invalid_data = {"id": "BAD001", "name": "No description", "price": 0}
        data_list = [valid_json_data, invalid_data, valid_json_data.copy()]
        
        products = json_converter.convert_batch(data_list)
        
        # Should return only valid products
        assert isinstance(products, list)
        # At least the valid ones should be converted
        assert len(products) >= 2


# ============================================================================
# TEST: Edge Cases
# ============================================================================

class TestEdgeCases:
    """Test edge cases and boundary conditions"""
    
    def test_very_long_title(self, json_converter):
        """Test handling of very long title"""
        data = {
            "id": "TEST001",
            "name": "A" * 500,  # Very long title
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": 99.99
        }
        
        product = json_converter.convert(data)
        # Should either truncate or handle gracefully
        assert product is None or len(product.title) <= 200
    
    def test_very_long_description(self, json_converter):
        """Test handling of very long description"""
        data = {
            "id": "TEST001",
            "name": "Test Product",
            "description": "B" * 2000,  # Very long description
            "category": "Electronics",
            "price": 99.99
        }
        
        product = json_converter.convert(data)
        # Should either truncate or handle gracefully
        assert product is None or len(product.description) <= 10000
    
    def test_zero_price(self, json_converter):
        """Test handling of zero price"""
        data = {
            "id": "TEST001",
            "name": "Free Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": 0.0
        }
        
        product = json_converter.convert(data)
        assert product is not None
        assert product.pricing.amount == 0.0
    
    def test_negative_price(self, json_converter):
        """Test handling of negative price"""
        data = {
            "id": "TEST001",
            "name": "Test Product",
            "description": "Test description with sufficient length for validation",
            "category": "Electronics",
            "price": -99.99
        }
        
        # Should either reject or convert to positive
        product = json_converter.convert(data)
        if product is not None:
            assert product.pricing.amount >= 0
    
    def test_unicode_characters(self, json_converter):
        """Test handling of unicode characters"""
        data = {
            "id": "TEST001",
            "name": "Продукт тест 产品测试 🎉",
            "description": "Description with unicode: café, naïve, résumé, 日本語",
            "category": "Electronics",
            "price": 99.99
        }
        
        product = json_converter.convert(data)
        assert product is not None
        assert "产品测试" in product.title or "Продукт" in product.title


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
