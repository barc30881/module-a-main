"""
Schema Converters - Transform External Data to Module A Standard Schema

Module A Schema Conversion Layer
Meeting Reference: November 17, 2025 Requirements Document
Developer: Engr. Chidera Stanley
Reviewer: M. Abdul (Lead Engineer)

Purpose:
    Implements schema conversion logic to transform heterogeneous external
    data sources (APIs, CSV, XLSX, JSON, forms) into the Module A standard
    internal schema.

Supported Conversions:
    1. MOD1000 API → ModuleAStandardProduct
    2. CSV Upload → ModuleAStandardProduct
    3. XLSX Upload → ModuleAStandardProduct
    4. JSON Upload → ModuleAStandardProduct
    5. Manual Form → ModuleAStandardProduct

Deliverable: B - Schema Conversion Logic (Nov 30, 2025)
"""

from typing import Dict, List, Any, Optional
from datetime import datetime
import json
import csv
import io
import openpyxl
import re
from pathlib import Path
from urllib.parse import urlparse
import ipaddress
import socket
import logging

try:
    from .module_a_config import config
    DEFAULT_COUNTRY = config.DEFAULT_COUNTRY
    DEFAULT_CURRENCY = config.DEFAULT_CURRENCY
except ImportError:
    DEFAULT_COUNTRY = "India"
    DEFAULT_CURRENCY = "INR"

from .module_a_input_schema import (
    ModuleAStandardProduct,
    ModuleAInputBatch,
    ProductImage,
    ProductLocation,
    ProductPricing,
    ProductSpecification,
    ContactInformation,
    InputSource,
    ProductCategory,
    ProductStatus,
    PriceType
)


class ValidationError(Exception):
    """Custom exception for validation errors"""
    pass


# Simple DNS cache to improve performance and reduce DNS rebinding window
_dns_cache = {}
_dns_cache_max_size = 1000

def validate_url(url: str) -> bool:
    """Validate URL and block private/local IP addresses to prevent SSRF.
    
    WARNING: DNS rebinding attacks can still bypass this validation.
    For production use, consider:
    - Using a whitelist of allowed domains
    - Implementing request-time IP validation (not just at validation time)
    - Using a proxy service for external URL fetching
    
    Args:
        url: URL string to validate
        
    Returns:
        True if URL is valid and not pointing to private IP, False otherwise
    """
    try:
        parsed = urllib.parse.urlparse(url)
        
        # Only allow http/https protocols
        if parsed.scheme not in ['http', 'https']:
            return False
        
        # Extract hostname without port
        hostname = parsed.netloc.split(':')[0].lower()
        
        # Block localhost variations
        if hostname in ['localhost', '0.0.0.0']:
            return False
        
        # Check cache first to reduce DNS lookups
        if hostname in _dns_cache:
            ip_str = _dns_cache[hostname]
        else:
            # Try to resolve hostname to IP address
            try:
                ip_str = socket.gethostbyname(hostname)
                # Add to cache with simple size limit
                if len(_dns_cache) < _dns_cache_max_size:
                    _dns_cache[hostname] = ip_str
            except (socket.gaierror, ValueError, OSError):
                # If hostname resolution fails, it's invalid
                return False
        
        try:
            ip = ipaddress.ip_address(ip_str)
            
            # Block loopback addresses (127.0.0.0/8)
            if ip.is_loopback:
                return False
            
            # Block private addresses (RFC 1918)
            if ip.is_private:
                return False
            
            # Block link-local addresses (169.254.0.0/16)
            if ip.is_link_local:
                return False
            
            # Block reserved addresses
            if ip.is_reserved:
                return False
            
            # Block multicast addresses
            if ip.is_multicast:
                return False
        except ValueError:
            return False
        
        return True
    except Exception:
        return False


def validate_email(email: str) -> bool:
    """Validate email format using email-validator library.
    
    Args:
        email: Email string to validate
        
    Returns:
        True if valid email format, False otherwise
    """
    if not email or not isinstance(email, str):
        return False
    
    try:
        from email_validator import validate_email as validate_email_lib
        validate_email_lib(email)
        return True
    except Exception:
        # If validation fails or library not available, return False
        return False


def str_to_enum(value: str, enum_class, default=None):
    """Convert string to enum value with normalization.
    
    Args:
        value: String value to convert
        enum_class: Enum class to convert to
        default: Default value if conversion fails
        
    Returns:
        Enum value or default
    """
    if not value:
        return default
    
    try:
        normalized = value.upper().replace(" ", "_").replace("-", "_")
        return enum_class[normalized]
    except KeyError:
        return default


class SchemaConverter:
    """Base class for schema converters"""
    
    def __init__(self, brand: str, brand_id: str, source: InputSource):
        self.brand = brand
        self.brand_id = brand_id
        self.source = source
        self.validation_errors: List[Dict[str, Any]] = []
        self.logger = logging.getLogger(f\"{__name__}.{self.__class__.__name__}\")
    
    def validate_required_fields(self, data: Dict[str, Any], required_fields: List[str]) -> bool:
        \"\"\"Validate that all required fields are present\"\"\"
        if data is None:
            error = {
                \"error\": \"Data is None\",
                \"fields\": required_fields,
                \"data\": data
            }
            self.validation_errors.append(error)
            self.logger.warning(\"Validation failed: data is None\", extra={\"required_fields\": required_fields})\n            return False\n            \n        missing_fields = [field for field in required_fields if field not in data or data[field] is None]\n        \n        if missing_fields:\n            error = {\n                \"error\": \"Missing required fields\",\n                \"fields\": missing_fields,\n            }\n            self.validation_errors.append(error)\n            self.logger.warning(\n                \"Missing required fields in conversion\",\n                extra={\n                    \"missing_fields\": missing_fields,\n                    \"source\": self.source.value,\n                    \"brand\": self.brand\n                }\n            )    def generate_product_id(self, external_id: Optional[str] = None) -> str:
        """Generate unique product ID"""
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        if external_id:
            return f"MOD-A-{external_id}-{timestamp}"
        return f"MOD-A-PROD-{timestamp}"
    
    def _parse_images(self, image_data: Any, title: str = "") -> List[ProductImage]:
        """Parse image data into ProductImage list with URL validation.
        
        Args:
            image_data: Can be string (comma-separated URLs), list of URLs, or list of dicts
            title: Product title for alt text
            
        Returns:
            List of validated ProductImage objects
        """
        images = []
        
        if not image_data:
            return images
        
        # Handle string (comma-separated URLs)
        if isinstance(image_data, str):
            urls = [url.strip() for url in image_data.split(",")]
        # Handle list of URLs
        elif isinstance(image_data, list) and all(isinstance(item, str) for item in image_data):
            urls = image_data
        # Handle list of dicts with 'url' key
        elif isinstance(image_data, list):
            for idx, img in enumerate(image_data):
                if isinstance(img, dict):
                    url = img.get("url", "")
                    if validate_url(url):
                        images.append(ProductImage(
                            url=url,
                            alt_text=img.get("alt_text") or title,
                            caption=img.get("caption"),
                            is_primary=idx == 0,
                            order=idx
                        ))
            return images
        else:
            return images
        
        # Validate and create ProductImage objects from URLs
        for idx, url in enumerate(urls):
            if validate_url(url):
                images.append(ProductImage(
                    url=url,
                    alt_text=title,
                    is_primary=idx == 0,
                    order=idx
                ))
        
        return images
    
    def _parse_location(self, data: Dict[str, Any]) -> Optional[ProductLocation]:
        """Parse location data into ProductLocation object.
        
        Args:
            data: Dictionary containing location fields
            
        Returns:
            ProductLocation object or None
        """
        # Check if we have location data
        if data.get("location"):
            loc_data = data["location"]
        elif data.get("city") or data.get("address"):
            loc_data = data
        else:
            return None
        
        try:
            return ProductLocation(
                address=loc_data.get("address"),
                city=loc_data.get("city"),
                state=loc_data.get("state"),
                country=loc_data.get("country", DEFAULT_COUNTRY),
                postal_code=loc_data.get("postal_code"),
                latitude=float(loc_data["latitude"]) if loc_data.get("latitude") else None,
                longitude=float(loc_data["longitude"]) if loc_data.get("longitude") else None
            )
        except (ValueError, TypeError) as e:
            self.validation_errors.append({
                "error": f"Invalid location data: {str(e)}",
                "data": loc_data
            })
            return None
    
    def _parse_contact(self, data: Dict[str, Any]) -> Optional[ContactInformation]:
        """Parse contact data into ContactInformation object with validation.
        
        Args:
            data: Dictionary containing contact fields
            
        Returns:
            ContactInformation object or None
        """
        # Check for contact data
        if data.get("contact"):
            contact_data = data["contact"]
        elif data.get("contact_email") or data.get("contact_phone"):
            contact_data = {
                "name": data.get("contact_name"),
                "phone": data.get("contact_phone"),
                "email": data.get("contact_email"),
                "website": data.get("website")
            }
        else:
            return None
        
        # Validate email if present
        email = contact_data.get("email")
        if email and not validate_email(email):
            self.validation_errors.append({
                "warning": f"Invalid email format: {email}"
            })
            email = None
        
        # Validate website URL if present
        website = contact_data.get("website")
        if website and not validate_url(website):
            self.validation_errors.append({
                "warning": f"Invalid website URL: {website}"
            })
            website = None
        
        return ContactInformation(
            name=contact_data.get("name"),
            phone=contact_data.get("phone"),
            email=email,
            website=website
        )
    
    def _parse_tags(self, tag_data: Any) -> List[str]:
        """Parse tags from string or list.
        
        Args:
            tag_data: Can be string (comma-separated) or list
            
        Returns:
            List of tag strings
        """
        if not tag_data:
            return []
        
        if isinstance(tag_data, str):
            return [tag.strip() for tag in tag_data.split(",") if tag.strip()]
        elif isinstance(tag_data, list):
            return [str(tag).strip() for tag in tag_data if tag]
        
        return []
    
    def convert(self, data: Any) -> Optional[ModuleAStandardProduct]:
        """Convert external data to standard schema - to be implemented by subclasses"""
        raise NotImplementedError("Subclasses must implement convert() method")


class MOD1000Converter(SchemaConverter):
    """Converter for MOD1000 API data"""
    
    def __init__(self, brand: str, brand_id: str):
        super().__init__(brand, brand_id, InputSource.API_MOD1000)
    
    def convert_batch(self, data_list: List[Dict[str, Any]]) -> List[ModuleAStandardProduct]:
        """Convert batch of MOD1000 API responses to standard schema"""
        products = []
        for data in data_list:
            product = self.convert(data)
            if product:
                products.append(product)
        return products
    
    def convert(self, data: Dict[str, Any]) -> Optional[ModuleAStandardProduct]:
        """Convert MOD1000 API response to standard schema"""
        
        # Validate required fields
        required_fields = ["id", "name", "description", "price"]
        if not self.validate_required_fields(data, required_fields):
            return None
        
        try:
            # Extract pricing information
            pricing = ProductPricing(
                amount=float(data.get("price", 0)),
                currency=data.get("currency", DEFAULT_CURRENCY),
                price_type=PriceType.NEGOTIABLE if data.get("negotiable", False) else PriceType.FIXED,
                original_price=float(data.get("original_price")) if data.get("original_price") else None,
                discount_percentage=float(data.get("discount_percentage")) if data.get("discount_percentage") else None
            )
            
            # Extract images with URL validation
            images = self._parse_images(data.get("images"), data.get("name", ""))
            
            # Extract location
            location = self._parse_location(data)
            
            # Extract specifications
            specifications = []
            if data.get("specifications"):
                for key, value in data["specifications"].items():
                    spec_data = value if isinstance(value, dict) else {"value": str(value)}
                    specifications.append(ProductSpecification(
                        key=key,
                        value=str(spec_data.get("value", "")),
                        unit=spec_data.get("unit")
                    ))
            
            # Extract contact information with validation
            contact = self._parse_contact(data)
            
            # Create standard product
            product = ModuleAStandardProduct(
                product_id=self.generate_product_id(str(data.get("id"))),
                external_id=str(data.get("id")),
                source=self.source,
                brand=self.brand,
                brand_id=self.brand_id,
                title=data.get("name", ""),
                description=data.get("description", ""),
                short_description=data.get("short_description") or data.get("tagline"),
                category=self._map_category(data.get("category")),
                subcategory=data.get("subcategory"),
                pricing=pricing,
                images=images,
                video_url=data.get("video_url"),
                location=location,
                specifications=specifications,
                tags=data.get("tags", []),
                features=data.get("features", []),
                status=self._map_status(data.get("status")),
                available_from=data.get("available_from"),
                available_until=data.get("available_until"),
                contact=contact,
                raw_data=data,
                custom_fields=data.get("custom_fields", {})
            )
            
            return product
            
        except Exception as e:
            self.validation_errors.append({
                "error": f"Conversion error: {str(e)}",
                "data": data
            })
            return None
    
    def _map_category(self, category: Optional[str]) -> ProductCategory:
        """Map external category to standard category"""
        if not category:
            return ProductCategory.OTHER
        
        category_lower = category.lower()
        
        if "real estate" in category_lower or "property" in category_lower or "villa" in category_lower:
            return ProductCategory.REAL_ESTATE
        elif "car" in category_lower or "vehicle" in category_lower or "automotive" in category_lower:
            return ProductCategory.AUTOMOTIVE
        elif "electronic" in category_lower or "gadget" in category_lower:
            return ProductCategory.ELECTRONICS
        elif "fashion" in category_lower or "clothing" in category_lower or "apparel" in category_lower:
            return ProductCategory.FASHION
        elif "home" in category_lower or "furniture" in category_lower:
            return ProductCategory.HOME_GOODS
        elif "service" in category_lower:
            return ProductCategory.SERVICES
        else:
            return ProductCategory.OTHER
    
    def _map_status(self, status: Optional[str]) -> ProductStatus:
        """Map external status to standard status"""
        if not status:
            return ProductStatus.AVAILABLE
        
        status_lower = status.lower()
        
        if status_lower in ["available", "active", "in stock"]:
            return ProductStatus.AVAILABLE
        elif status_lower in ["sold", "sold out"]:
            return ProductStatus.SOLD
        elif status_lower in ["pending", "processing"]:
            return ProductStatus.PENDING
        elif status_lower in ["reserved", "on hold"]:
            return ProductStatus.RESERVED
        else:
            return ProductStatus.UNAVAILABLE


class CSVConverter(SchemaConverter):
    """Converter for CSV file uploads"""
    
    def __init__(self, brand: str, brand_id: str):
        super().__init__(brand, brand_id, InputSource.MANUAL_CSV)
    
    def convert_batch(self, csv_content: str) -> List[ModuleAStandardProduct]:
        """Convert CSV file to list of standard products"""
        products = []
        
        try:
            csv_reader = csv.DictReader(io.StringIO(csv_content))
            
            for row in csv_reader:
                product = self.convert(row)
                if product:
                    products.append(product)
        
        except Exception as e:
            self.validation_errors.append({
                "error": f"CSV parsing error: {str(e)}",
                "content": csv_content[:200]
            })
        
        return products
    
    def convert(self, data: Dict[str, Any]) -> Optional[ModuleAStandardProduct]:
        """Convert single CSV row to standard schema"""
        
        # Validate required fields
        required_fields = ["title", "description", "price"]
        if not self.validate_required_fields(data, required_fields):
            return None
        
        try:
            # Parse pricing
            pricing = ProductPricing(
                amount=float(data.get("price", 0)),
                currency=data.get("currency", "INR"),
                price_type=PriceType[data.get("price_type", "FIXED").upper().replace(" ", "_")],
                original_price=float(data.get("original_price")) if data.get("original_price") else None
            )
            
            # Parse images with validation
            image_field = data.get("image_urls") or data.get("images")
            images = self._parse_images(image_field, data.get("title", ""))
            
            # Parse location
            location = self._parse_location(data)
            
            # Parse specifications (key:value pairs separated by semicolons)
            specifications = []
            if data.get("specifications"):
                specs = data["specifications"].split(";")
                for spec in specs:
                    if ":" in spec:
                        key, value = spec.split(":", 1)
                        specifications.append(ProductSpecification(
                            key=key.strip(),
                            value=value.strip()
                        ))
            
            # Parse tags
            tags = self._parse_tags(data.get("tags"))
            
            # Parse features
            features = self._parse_tags(data.get("features"))
            
            # Parse contact with validation
            contact = self._parse_contact(data)
            
            # Parse category with better error handling
            category = str_to_enum(data.get("category"), ProductCategory, ProductCategory.OTHER)
            if not category:
                self.validation_errors.append({
                    "warning": f"Invalid category '{data.get('category')}', using OTHER"
                })
                category = ProductCategory.OTHER
            
            # Parse status with better error handling
            status = str_to_enum(data.get("status"), ProductStatus, ProductStatus.AVAILABLE)
            if not status:
                self.validation_errors.append({
                    "warning": f"Invalid status '{data.get('status')}', using AVAILABLE"
                })
                status = ProductStatus.AVAILABLE
            
            # Validate video URL if present
            video_url = data.get("video_url")
            if video_url and not validate_url(video_url):
                self.validation_errors.append({
                    "warning": f"Invalid video URL: {video_url}"
                })
                video_url = None
            
            product = ModuleAStandardProduct(
                product_id=self.generate_product_id(data.get("external_id")),
                external_id=data.get("external_id"),
                source=self.source,
                brand=self.brand,
                brand_id=self.brand_id,
                title=data.get("title", ""),
                description=data.get("description", ""),
                short_description=data.get("short_description"),
                category=category,
                subcategory=data.get("subcategory"),
                pricing=pricing,
                images=images,
                video_url=video_url,
                location=location,
                specifications=specifications,
                tags=tags,
                features=features,
                status=status,
                available_from=data.get("available_from"),
                available_until=data.get("available_until"),
                contact=contact,
                raw_data=data
            )
            
            return product
            
        except Exception as e:
            self.validation_errors.append({
                "error": f"Conversion error: {str(e)}",
                "data": data
            })
            return None


class XLSXConverter(SchemaConverter):
    """Converter for XLSX file uploads"""
    
    def __init__(self, brand: str, brand_id: str):
        super().__init__(brand, brand_id, InputSource.MANUAL_XLSX)
    
    def convert_batch(self, xlsx_content: bytes) -> List[ModuleAStandardProduct]:
        """Convert XLSX file to list of standard products"""
        products = []
        
        try:
            wb = openpyxl.load_workbook(io.BytesIO(xlsx_content), data_only=True)
            sheet = wb.active
            
            # Get headers from first row
            headers = [cell.value for cell in next(sheet.iter_rows(min_row=1, max_row=1))]
            
            # Process each data row
            for row in sheet.iter_rows(min_row=2, values_only=True):
                data = dict(zip(headers, row))
                product = self.convert(data)
                if product:
                    products.append(product)
        
        except Exception as e:
            self.validation_errors.append({
                "error": f"XLSX parsing error: {str(e)}",
                "content": str(xlsx_content)[:200]
            })
        
        return products
    
    def convert(self, data: Dict[str, Any]) -> Optional[ModuleAStandardProduct]:
        """Convert single XLSX row to standard schema"""
        
        # Validate required fields
        required_fields = ["title", "description", "price"]
        if not self.validate_required_fields(data, required_fields):
            return None
        
        try:
            # Parse pricing
            pricing = ProductPricing(
                amount=float(data.get("price", 0)),
                currency=data.get("currency", "INR"),
                price_type=PriceType[data.get("price_type", "FIXED").upper().replace(" ", "_")],
                original_price=float(data.get("original_price")) if data.get("original_price") else None
            )
            
            # Parse images (comma-separated URLs)
            images = []
            if data.get("image_urls"):
                urls = str(data["image_urls"]).split(",")
                for idx, url in enumerate(urls):
                    images.append(ProductImage(
                        url=url.strip(),
                        alt_text=data.get("title", ""),
                        is_primary=idx == 0,
                        order=idx
                    ))
            
            # Parse location
            location = None
            if data.get("city") or data.get("address"):
                location = ProductLocation(
                    address=data.get("address"),
                    city=data.get("city"),
                    state=data.get("state"),
                    country=data.get("country", DEFAULT_COUNTRY),
                    postal_code=data.get("postal_code")
                )
            
            # Parse specifications (key:value pairs separated by semicolons)
            specifications = []
            if data.get("specifications"):
                specs = str(data["specifications"]).split(";")
                for spec in specs:
                    if ":" in spec:
                        key, value = spec.split(":", 1)
                        specifications.append(ProductSpecification(
                            key=key.strip(),
                            value=value.strip()
                        ))
            
            # Parse tags (comma-separated)
            tags = []
            if data.get("tags"):
                tags = [tag.strip() for tag in str(data["tags"]).split(",")]
            
            # Parse features (comma-separated)
            features = []
            if data.get("features"):
                features = [feature.strip() for feature in str(data["features"]).split(",")]
            
            # Parse contact
            contact = None
            if data.get("contact_email") or data.get("contact_phone"):
                contact = ContactInformation(
                    name=data.get("contact_name"),
                    phone=data.get("contact_phone"),
                    email=data.get("contact_email"),
                    website=data.get("website")
                )
            
            product = ModuleAStandardProduct(
                product_id=self.generate_product_id(data.get("external_id")),
                external_id=data.get("external_id"),
                source=self.source,
                brand=self.brand,
                brand_id=self.brand_id,
                title=data.get("title", ""),
                description=data.get("description", ""),
                short_description=data.get("short_description"),
                category=ProductCategory[data.get("category", "OTHER").upper().replace(" ", "_")],
                subcategory=data.get("subcategory"),
                pricing=pricing,
                images=images,
                video_url=data.get("video_url"),
                location=location,
                specifications=specifications,
                tags=tags,
                features=features,
                status=ProductStatus[data.get("status", "AVAILABLE").upper()],
                available_from=data.get("available_from"),
                available_until=data.get("available_until"),
                contact=contact,
                raw_data=data
            )
            
            return product
            
        except Exception as e:
            self.validation_errors.append({
                "error": f"Conversion error: {str(e)}",
                "data": data
            })
            return None


class JSONConverter(SchemaConverter):
    """Converter for JSON file uploads"""
    
    def __init__(self, brand: str, brand_id: str):
        super().__init__(brand, brand_id, InputSource.MANUAL_JSON)
    
    def convert_batch(self, json_content) -> List[ModuleAStandardProduct]:
        """Convert JSON file to list of standard products"""
        products = []
        
        try:
            # Handle both JSON string and already-parsed list/dict
            if isinstance(json_content, str):
                data = json.loads(json_content)
            else:
                data = json_content
            
            # Handle both single object and array
            items = data if isinstance(data, list) else [data]
            
            for item in items:
                product = self.convert(item)
                if product:
                    products.append(product)
        
        except json.JSONDecodeError as e:
            self.validation_errors.append({
                "error": f"JSON parsing error: {str(e)}",
                "content": json_content[:200]
            })
        
        return products
    
    def convert(self, data: Dict[str, Any]) -> Optional[ModuleAStandardProduct]:
        """Convert JSON object to standard schema"""
        
        # JSON format is more flexible - similar to MOD1000 converter
        # Reuse MOD1000 converter logic but with different source
        mod1000_converter = MOD1000Converter(self.brand, self.brand_id)
        mod1000_converter.source = self.source
        
        product = mod1000_converter.convert(data)
        
        if mod1000_converter.validation_errors:
            self.validation_errors.extend(mod1000_converter.validation_errors)
        
        return product


class FormConverter(SchemaConverter):
    """Converter for form-based manual submissions"""
    def __init__(self, brand: str, brand_id: str):
        super().__init__(brand, brand_id, InputSource.MANUAL_FORM)

    def convert(self, data: Dict[str, Any]) -> Optional[ModuleAStandardProduct]:
        """Convert form data to standard schema"""
        # Validate required fields
        required_fields = ["title", "description", "price", "category"]
        if not self.validate_required_fields(data, required_fields):
            return None
        try:
            # Parse pricing
            pricing = ProductPricing(
                amount=float(data.get("price", 0)),
                currency=data.get("currency", "INR"),
                price_type=PriceType[data.get("price_type", "FIXED")],
                original_price=float(data.get("original_price")) if data.get("original_price") else None,
                discount_percentage=float(data.get("discount_percentage")) if data.get("discount_percentage") else None
            )
            # Handle uploaded images
            images = []
            if data.get("images"):
                for idx, img in enumerate(data["images"]):
                    images.append(ProductImage(
                        url=img.get("url", ""),
                        alt_text=img.get("alt_text") or data.get("title", ""),
                        caption=img.get("caption"),
                        is_primary=img.get("is_primary", idx == 0),
                        order=idx
                    ))
            # Parse location
            location = None
            if any(data.get(field) for field in ["address", "city", "state"]):
                location = ProductLocation(
                    address=data.get("address"),
                    city=data.get("city"),
                    state=data.get("state"),
                    country=data.get("country", "India"),
                    postal_code=data.get("postal_code"),
                    latitude=float(data.get("latitude")) if data.get("latitude") else None,
                    longitude=float(data.get("longitude")) if data.get("longitude") else None
                )
            # Parse specifications
            specifications = []
            if data.get("specifications"):
                for spec in data["specifications"]:
                    specifications.append(ProductSpecification(
                        key=spec.get("key", ""),
                        value=spec.get("value", ""),
                        unit=spec.get("unit")
                    ))
            # Parse contact
            contact = None
            if data.get("contact"):
                contact_data = data["contact"]
                contact = ContactInformation(
                    name=contact_data.get("name"),
                    phone=contact_data.get("phone"),
                    email=contact_data.get("email"),
                    website=contact_data.get("website")
                )
            
            # Map category and status properly
            try:
                category = ProductCategory[data.get("category").upper()]
            except (KeyError, AttributeError):
                category = ProductCategory.OTHER
            
            try:
                status = ProductStatus[data.get("status", "AVAILABLE").upper()]
            except KeyError:
                status = ProductStatus.AVAILABLE
            
            # Parse tags - handle both list and comma-separated string
            tags = data.get("tags", [])
            if isinstance(tags, str):
                tags = [tag.strip() for tag in tags.split(",") if tag.strip()]
            
            product = ModuleAStandardProduct(
                product_id=self.generate_product_id(data.get("external_id")),
                external_id=data.get("external_id"),
                source=self.source,
                brand=self.brand,
                brand_id=self.brand_id,
                title=data.get("title", ""),
                description=data.get("description", ""),
                short_description=data.get("short_description"),
                category=category,
                subcategory=data.get("subcategory"),
                pricing=pricing,
                images=images,
                video_url=data.get("video_url"),
                location=location,
                specifications=specifications,
                tags=tags,
                features=data.get("features", []),
                status=status,
                available_from=data.get("available_from"),
                available_until=data.get("available_until"),
                contact=contact,
                raw_data=data,
                custom_fields=data.get("custom_fields", {})
            )
            return product
        except Exception as e:
            self.validation_errors.append({
                "error": f"Conversion error: {str(e)}",
                "data": data
            })
            return None


class ConverterFactory:
    """Factory class to get appropriate converter based on source type"""
    
    @staticmethod
    def get_converter(source: InputSource, brand: str, brand_id: str) -> SchemaConverter:
        """Get converter for specific source type"""
        if source == InputSource.API_MOD1000:
            return MOD1000Converter(brand, brand_id)
        elif source == InputSource.MANUAL_CSV:
            return CSVConverter(brand, brand_id)
        elif source == InputSource.MANUAL_XLSX:
            return XLSXConverter(brand, brand_id)
        elif source == InputSource.MANUAL_JSON:
            return JSONConverter(brand, brand_id)
        elif source == InputSource.MANUAL_FORM:
            return FormConverter(brand, brand_id)
        elif source == InputSource.API_PARTNER:
            # Partner APIs use JSON format
            return JSONConverter(brand, brand_id)
        else:
            # Default to JSON converter for unknown sources
            return JSONConverter(brand, brand_id)
