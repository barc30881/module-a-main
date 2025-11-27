"""
Data Validation Layer for Module A

Module A Validation System
Meeting Reference: November 17, 2025 Requirements Document
Developer: Engr. Chidera Stanley
Reviewer: M. Abdul (Lead Engineer)

Purpose:
    Validates incoming data from all sources before transformation.
    Ensures data quality and consistency across heterogeneous inputs.

Validation Rules:
    - Required field validation
    - Data type validation
    - Format validation (dates, URLs, emails, etc.)
    - Business logic validation
    - Referential integrity

Deliverable: B - Validation Logic (Nov 30, 2025)
"""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import re
from urllib.parse import urlparse
from pydantic import ValidationError as PydanticValidationError
from email_validator import validate_email as validate_email_lib, EmailNotValidError

from .module_a_input_schema import ModuleAStandardProduct, ModuleAInputBatch


class ValidationResult:
    """Container for validation results"""
    
    def __init__(self):
        self.is_valid: bool = True
        self.errors: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []
    
    def add_error(self, field: str, message: str, value: Any = None):
        """Add validation error"""
        self.is_valid = False
        self.errors.append({
            "field": field,
            "message": message,
            "value": value
        })
    
    def add_warning(self, field: str, message: str, value: Any = None):
        """Add validation warning"""
        self.warnings.append({
            "field": field,
            "message": message,
            "value": value
        })
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings
        }


class DataValidator:
    """Main validation class for Module A data"""
    
    # Regex patterns
    PHONE_PATTERN = re.compile(r'^\+?[\d\s\-\(\)]{8,}$')
    DATE_PATTERN = re.compile(r'^\d{4}-\d{2}-\d{2}$')
    URL_PATTERN = re.compile(r'^https?://[\w\-\.]+(:\d+)?(/.*)?$')
    
    # Size limits for DoS prevention
    MAX_CSV_SIZE = 50 * 1024 * 1024  # 50MB
    MAX_JSON_SIZE = 10 * 1024 * 1024  # 10MB
    
    def __init__(self):
        self.result = ValidationResult()
    
    def validate_product(self, product_data: Dict[str, Any]) -> ValidationResult:
        """Validate product data before conversion"""
        self.result = ValidationResult()
        
        # Required field validation
        self._validate_required_fields(product_data)
        
        # Field-specific validation
        if "contact_email" in product_data and product_data["contact_email"]:
            try:
                validate_email_lib(product_data["contact_email"])
            except EmailNotValidError as e:
                self.result.add_error("contact_email", f"Invalid email format: {str(e)}", None)
        
        if "title" in product_data:
            self._validate_title(product_data["title"])
        
        if "description" in product_data:
            self._validate_description(product_data["description"])
        
        if "price" in product_data:
            self._validate_price(product_data["price"])
        
        if "images" in product_data:
            self._validate_images(product_data["images"])
        
        if "contact" in product_data:
            self._validate_contact(product_data["contact"])
        
        if "location" in product_data:
            self._validate_location(product_data["location"])
        
        if "available_from" in product_data or "available_until" in product_data:
            self._validate_availability_dates(
                product_data.get("available_from"),
                product_data.get("available_until")
            )
        
        return self.result
    
    def validate_standard_product(self, product: ModuleAStandardProduct) -> ValidationResult:
        """Validate already converted standard product"""
        self.result = ValidationResult()
        
        try:
            # Pydantic already validates the schema
            # Additional business logic validation
            
            # Check pricing consistency
            if product.pricing.original_price and product.pricing.amount:
                if product.pricing.amount > product.pricing.original_price:
                    self.result.add_warning(
                        "pricing",
                        "Current price is higher than original price",
                        {
                            "amount": product.pricing.amount,
                            "original_price": product.pricing.original_price
                        }
                    )
            
            # Check image availability
            if not product.images:
                self.result.add_warning(
                    "images",
                    "No product images provided",
                    None
                )
            
            # Check for primary image
            if product.images:
                has_primary = any(img.is_primary for img in product.images)
                if not has_primary:
                    self.result.add_warning(
                        "images",
                        "No primary image designated",
                        None
                    )
            
            # Check description length
            if len(product.description) < 50:
                self.result.add_warning(
                    "description",
                    "Description seems too short",
                    len(product.description)
                )
            
        except Exception as e:
            self.result.add_error(
                "product",
                f"Validation error: {str(e)}",
                None
            )
        
        return self.result
    
    def validate_batch(self, batch: ModuleAInputBatch) -> ValidationResult:
        """Validate entire batch"""
        self.result = ValidationResult()
        
        if not batch.products:
            self.result.add_error(
                "products",
                "Batch contains no products",
                None
            )
        
        if batch.total_products != len(batch.products):
            self.result.add_warning(
                "total_products",
                "Product count mismatch",
                {
                    "declared": batch.total_products,
                    "actual": len(batch.products)
                }
            )
        
        # Validate each product
        for idx, product in enumerate(batch.products):
            product_result = self.validate_standard_product(product)
            if not product_result.is_valid:
                self.result.add_error(
                    f"products[{idx}]",
                    "Product validation failed",
                    product_result.errors
                )
        
        return self.result
    
    def _validate_required_fields(self, data: Dict[str, Any]):
        """Validate required fields presence"""
        required = ["title", "description"]
        
        for field in required:
            if field not in data or not data[field]:
                self.result.add_error(
                    field,
                    f"Required field '{field}' is missing or empty",
                    data.get(field)
                )
    
    def _validate_title(self, title: Any):
        """Validate product title"""
        if not isinstance(title, str):
            self.result.add_error("title", "Title must be a string", title)
            return
        
        if len(title) < 3:
            self.result.add_error("title", "Title too short (minimum 3 characters)", len(title))
        
        if len(title) > 200:
            self.result.add_error("title", "Title too long (maximum 200 characters)", len(title))
    
    def _validate_description(self, description: Any):
        """Validate product description"""
        if not isinstance(description, str):
            self.result.add_error("description", "Description must be a string", description)
            return
        
        if len(description) < 10:
            self.result.add_warning("description", "Description seems too short", len(description))
        
        if len(description) > 10000:
            self.result.add_error("description", "Description too long (maximum 10000 characters)", len(description))
    
    def _validate_price(self, price: Any):
        """Validate pricing"""
        try:
            price_float = float(price)
            if price_float < 0:
                self.result.add_error("price", "Price cannot be negative", price)
            elif price_float == 0:
                self.result.add_warning("price", "Price is set to zero", price)
        except (ValueError, TypeError):
            self.result.add_error("price", "Invalid price format", price)
    
    def _validate_images(self, images: Any):
        """Validate product images"""
        if not isinstance(images, list):
            self.result.add_error("images", "Images must be a list", type(images))
            return
        
        for idx, img in enumerate(images):
            if isinstance(img, dict):
                if "url" not in img or not img["url"]:
                    self.result.add_error(
                        f"images[{idx}]",
                        "Image URL is required",
                        img
                    )
                elif not self._is_valid_url(img["url"]):
                    self.result.add_error(
                        f"images[{idx}].url",
                        "Invalid URL format",
                        img["url"]
                    )
    
    def _validate_contact(self, contact: Dict[str, Any]):\n        \"\"\"Validate contact information\"\"\"\n        if \"email\" in contact:\n            email = contact[\"email\"]\n            # Check for consecutive dots (invalid email pattern)\n            if \"..\" in email or not self.EMAIL_PATTERN.match(contact[\"email\"]):\n                self.result.add_error(\n                    \"contact.email\",\n                    \"Invalid email format\",\n                    contact[\"email\"]\n                )
        
        if "phone" in contact and contact["phone"]:
            if not self.PHONE_PATTERN.match(contact["phone"]):
                self.result.add_warning(
                    "contact.phone",
                    "Phone number format may be invalid",
                    contact["phone"]
                )
        
        if "website" in contact and contact["website"]:
            if not self._is_valid_url(contact["website"]):
                self.result.add_error(
                    "contact.website",
                    "Invalid website URL",
                    contact["website"]
                )
    
    def _validate_location(self, location: Dict[str, Any]):
        """Validate location data"""
        if "latitude" in location and location["latitude"]:
            try:
                lat = float(location["latitude"])
                if lat < -90 or lat > 90:
                    self.result.add_error(
                        "location.latitude",
                        "Latitude must be between -90 and 90",
                        lat
                    )
            except (ValueError, TypeError):
                self.result.add_error(
                    "location.latitude",
                    "Invalid latitude format",
                    location["latitude"]
                )
        
        if "longitude" in location and location["longitude"]:
            try:
                lon = float(location["longitude"])
                if lon < -180 or lon > 180:
                    self.result.add_error(
                        "location.longitude",
                        "Longitude must be between -180 and 180",
                        lon
                    )
            except (ValueError, TypeError):
                self.result.add_error(
                    "location.longitude",
                    "Invalid longitude format",
                    location["longitude"]
                )
    
    def _validate_availability_dates(self, available_from: Optional[str], available_until: Optional[str]):
        """Validate availability date ranges"""
        if available_from and not self.DATE_PATTERN.match(available_from):
            self.result.add_error(
                "available_from",
                "Date must be in YYYY-MM-DD format",
                available_from
            )
        
        if available_until and not self.DATE_PATTERN.match(available_until):
            self.result.add_error(
                "available_until",
                "Date must be in YYYY-MM-DD format",
                available_until
            )
        
        # Check date logic
        if available_from and available_until:
            try:
                from_date = datetime.strptime(available_from, "%Y-%m-%d")
                until_date = datetime.strptime(available_until, "%Y-%m-%d")
                
                if from_date > until_date:
                    self.result.add_error(
                        "availability_dates",
                        "available_from date is after available_until date",
                        {
                            "from": available_from,
                            "until": available_until
                        }
                    )
            except ValueError:
                pass  # Already caught by format validation
    
    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False


class BatchValidator:
    """Validator for batch operations"""
    
    def __init__(self):
        self.validator = DataValidator()
    
    def validate_csv_format(self, csv_content: str) -> ValidationResult:
        """Validate CSV file format with size limits"""
        result = ValidationResult()
        
        try:
            import csv
            import io
            import sys
            
            # Early size check to prevent DoS
            content_size = sys.getsizeof(csv_content)
            if content_size > DataValidator.MAX_CSV_SIZE:
                result.add_error(
                    "csv_size",
                    f"CSV content too large: {content_size} bytes exceeds {DataValidator.MAX_CSV_SIZE} bytes",
                    None
                )
                return result
            
            reader = csv.DictReader(io.StringIO(csv_content))
            headers = reader.fieldnames
            
            if not headers:
                result.add_error("csv", "CSV file has no headers", None)
                return result
            
            # Check for required columns
            required_columns = ["title", "description", "price"]
            missing_columns = [col for col in required_columns if col not in headers]
            
            if missing_columns:
                result.add_error(
                    "csv_headers",
                    "Missing required columns",
                    missing_columns
                )
            
            # Count rows
            row_count = sum(1 for _ in reader)
            if row_count == 0:
                result.add_warning("csv", "CSV file contains no data rows", 0)
            
        except Exception as e:
            result.add_error("csv", f"CSV format error: {str(e)}", None)
        
        return result
    
    def validate_json_format(self, json_content: str) -> ValidationResult:
        """Validate JSON file format with size limits"""
        result = ValidationResult()
        
        try:
            import json
            import sys
            
            # Early size check to prevent DoS
            content_size = sys.getsizeof(json_content)
            if content_size > DataValidator.MAX_JSON_SIZE:
                result.add_error(
                    "json_size",
                    f"JSON content too large: {content_size} bytes exceeds {DataValidator.MAX_JSON_SIZE} bytes",
                    None
                )
                return result
            
            data = json.loads(json_content)
            
            if not isinstance(data, (dict, list)):
                result.add_error(
                    "json",
                    "JSON must be an object or array",
                    type(data)
                )
            
            if isinstance(data, list) and len(data) == 0:
                result.add_warning("json", "JSON array is empty", 0)
            
        except json.JSONDecodeError as e:
            result.add_error("json", f"JSON parse error: {str(e)}", None)
        
        return result
