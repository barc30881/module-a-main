"""
Module A Input Schema - Standard Internal Schema

Purpose:
    Defines the unified internal schema for Module A that standardizes data
    from multiple input sources (APIs, CSV, XLSX, JSON, manual uploads).

Input Sources Supported:
    1. External APIs (MOD1000, partner APIs, etc.)
    2. Manual CSV uploads
    3. Manual XLSX uploads
    4. Manual JSON uploads
    5. Form-based product submissions

This schema is brand-agnostic and extensible to support multiple product
categories, brands, and data sources.

Deliverable: B - Internal Standard Schema (Nov 30, 2025)
"""

from pydantic import BaseModel, Field, field_validator, ConfigDict, HttpUrl
from typing import List, Optional, Dict, Any, Literal
from datetime import datetime
from enum import Enum

try:
    from .module_a_config import config
    DEFAULT_COUNTRY = config.DEFAULT_COUNTRY
    DEFAULT_CURRENCY = config.DEFAULT_CURRENCY
except ImportError:
    DEFAULT_COUNTRY = "India"
    DEFAULT_CURRENCY = "INR"


class ProductCategory(str, Enum):
    """Product category types"""
    REAL_ESTATE = "Real Estate"
    AUTOMOTIVE = "Automotive"
    ELECTRONICS = "Electronics"
    FASHION = "Fashion"
    HOME_GOODS = "Home Goods"
    SERVICES = "Services"
    OTHER = "Other"


class ProductStatus(str, Enum):
    """Product availability status"""
    AVAILABLE = "Available"
    SOLD = "Sold"
    PENDING = "Pending"
    RESERVED = "Reserved"
    UNAVAILABLE = "Unavailable"


class PriceType(str, Enum):
    """Price display type"""
    FIXED = "Fixed"
    NEGOTIABLE = "Negotiable"
    STARTING_FROM = "Starting From"
    CONTACT_FOR_PRICE = "Contact for Price"
    AUCTION = "Auction"


class InputSource(str, Enum):
    """Data ingestion source"""
    API_MOD1000 = "API - MOD1000"
    API_PARTNER = "API - Partner"
    MANUAL_CSV = "Manual - CSV"
    MANUAL_XLSX = "Manual - XLSX"
    MANUAL_JSON = "Manual - JSON"
    MANUAL_FORM = "Manual - Form"
    OTHER = "Other"


class ProductImage(BaseModel):
    """Product image asset"""
    
    url: str = Field(
        ...,
        description="Image URL or file path"
    )
    
    alt_text: Optional[str] = Field(
        default=None,
        description="Image alt text for accessibility"
    )
    
    caption: Optional[str] = Field(
        default=None,
        description="Image caption"
    )
    
    is_primary: bool = Field(
        default=False,
        description="Whether this is the primary/featured image"
    )
    
    order: Optional[int] = Field(
        default=None,
        ge=0,
        description="Display order (0 = first)"
    )


class ProductLocation(BaseModel):
    """Geographic location information"""
    
    address: Optional[str] = Field(
        default=None,
        description="Street address"
    )
    
    city: Optional[str] = Field(
        default=None,
        description="City name"
    )
    
    state: Optional[str] = Field(
        default=None,
        description="State/Province"
    )
    
    country: str = Field(
        default_factory=lambda: DEFAULT_COUNTRY,
        description="Country name"
    )
    
    postal_code: Optional[str] = Field(
        default=None,
        description="Postal/ZIP code"
    )
    
    latitude: Optional[float] = Field(
        default=None,
        ge=-90,
        le=90,
        description="Latitude coordinate"
    )
    
    longitude: Optional[float] = Field(
        default=None,
        ge=-180,
        le=180,
        description="Longitude coordinate"
    )


class ProductPricing(BaseModel):
    """Product pricing information"""
    
    amount: float = Field(
        ...,
        ge=0,
        description="Price amount"
    )
    
    currency: str = Field(
        default_factory=lambda: DEFAULT_CURRENCY,
        description="Currency code (ISO 4217)"
    )
    
    price_type: PriceType = Field(
        default=PriceType.FIXED,
        description="Type of pricing"
    )
    
    original_price: Optional[float] = Field(
        default=None,
        ge=0,
        description="Original price (before discount)"
    )
    
    discount_percentage: Optional[float] = Field(
        default=None,
        ge=0,
        le=100,
        description="Discount percentage"
    )
    
    model_config = ConfigDict(use_enum_values=True)


class ProductSpecification(BaseModel):
    """Product specifications and features"""
    
    key: str = Field(
        ...,
        description="Specification key/name (e.g., 'bedrooms', 'square_feet')"
    )
    
    value: str = Field(
        ...,
        description="Specification value"
    )
    
    unit: Optional[str] = Field(
        default=None,
        description="Unit of measurement (e.g., 'sq ft', 'kg')"
    )


class ContactInformation(BaseModel):
    """Contact information for inquiries"""
    
    name: Optional[str] = Field(
        default=None,
        description="Contact person name"
    )
    
    phone: Optional[str] = Field(
        default=None,
        description="Phone number"
    )
    
    email: Optional[str] = Field(
        default=None,
        description="Email address"
    )
    
    website: Optional[str] = Field(
        default=None,
        description="Website URL"
    )


class ModuleAStandardProduct(BaseModel):
    """
    Module A Standard Product Schema
    
    This is the unified internal schema that all external data sources
    are converted into. It provides a consistent data structure regardless
    of the original input format.
    
    All input sources (APIs, CSV, JSON, manual forms) must be transformed
    into this schema before being processed by Module A.
    """
    
    # Core Identification
    product_id: str = Field(
        ...,
        description="Unique product identifier (generated or from source)"
    )
    
    external_id: Optional[str] = Field(
        default=None,
        description="Original ID from external source (if applicable)"
    )
    
    source: InputSource = Field(
        ...,
        description="Data ingestion source"
    )
    
    brand: str = Field(
        ...,
        description="Brand name"
    )
    
    # Product Information
    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Product title/name"
    )
    
    description: str = Field(
        ...,
        min_length=1,
        description="Detailed product description"
    )
    
    short_description: Optional[str] = Field(
        default=None,
        max_length=500,
        description="Brief summary/tagline"
    )
    
    category: ProductCategory = Field(
        ...,
        description="Product category"
    )
    
    subcategory: Optional[str] = Field(
        default=None,
        description="Product subcategory"
    )
    
    # Pricing
    pricing: ProductPricing = Field(
        ...,
        description="Pricing information"
    )
    
    # Media
    images: List[ProductImage] = Field(
        default_factory=list,
        description="Product images"
    )
    
    video_url: Optional[str] = Field(
        default=None,
        description="Product video URL"
    )
    
    # Location (for location-based products)
    location: Optional[ProductLocation] = Field(
        default=None,
        description="Geographic location"
    )
    
    # Specifications
    specifications: List[ProductSpecification] = Field(
        default_factory=list,
        description="Product specifications and features"
    )
    
    # Additional Attributes
    tags: List[str] = Field(
        default_factory=list,
        description="Product tags for categorization"
    )
    
    features: List[str] = Field(
        default_factory=list,
        description="Key features/highlights"
    )
    
    # Availability
    status: ProductStatus = Field(
        default=ProductStatus.AVAILABLE,
        description="Product availability status"
    )
    
    available_from: Optional[str] = Field(
        default=None,
        description="Availability start date (YYYY-MM-DD)"
    )
    
    available_until: Optional[str] = Field(
        default=None,
        description="Availability end date (YYYY-MM-DD)"
    )
    
    # Contact
    contact: Optional[ContactInformation] = Field(
        default=None,
        description="Contact information for inquiries"
    )
    
    # Metadata
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Record creation timestamp (ISO 8601)"
    )
    
    updated_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Record last update timestamp (ISO 8601)"
    )
    
    ingested_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Data ingestion timestamp (ISO 8601)"
    )
    
    # Source-specific data
    raw_data: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Original raw data from source (for reference)"
    )
    
    custom_fields: Dict[str, Any] = Field(
        default_factory=dict,
        description="Custom/additional fields not covered by standard schema"
    )
    
    @field_validator("available_from", "available_until")
    @classmethod
    def validate_dates(cls, v: Optional[str]) -> Optional[str]:
        """Validate date format"""
        if v is not None:
            try:
                datetime.strptime(v, "%Y-%m-%d")
            except ValueError:
                raise ValueError("Date must be in YYYY-MM-DD format")
        return v
    
    model_config = ConfigDict(
        use_enum_values=True,
        json_schema_extra={
            "example": {
                "product_id": "MOD-A-PROD-12345",
                "external_id": "KH-VILLA-001",
                "source": "API - MOD1000",
                "brand": "Koloxo Homes",
                "title": "Luxury 4-Bedroom Villa in Kakkanad",
                "description": "Stunning contemporary villa with modern amenities, swimming pool, and landscaped garden in prime Kakkanad location.",
                "short_description": "Luxury villa with pool in Kakkanad",
                "category": "Real Estate",
                "subcategory": "Residential Villa",
                "pricing": {
                    "amount": 15000000,
                    "currency": "INR",
                    "price_type": "Negotiable",
                    "original_price": 16000000,
                    "discount_percentage": 6.25
                },
                "images": [
                    {
                        "url": "https://example.com/villa-ext.jpg",
                        "alt_text": "Villa exterior view",
                        "is_primary": True,
                        "order": 0
                    }
                ],
                "location": {
                    "address": "123 Main Road",
                    "city": "Kakkanad",
                    "state": "Kerala",
                    "country": "India",
                    "postal_code": "682030"
                },
                "specifications": [
                    {"key": "bedrooms", "value": "4", "unit": None},
                    {"key": "bathrooms", "value": "5", "unit": None},
                    {"key": "area", "value": "2500", "unit": "sq ft"}
                ],
                "tags": ["luxury", "villa", "kakkanad", "swimming-pool"],
                "features": [
                    "Swimming pool",
                    "Modern kitchen",
                    "Landscaped garden",
                    "24/7 security"
                ],
                "status": "Available",
                "contact": {
                    "name": "Sales Team",
                    "phone": "+91-1234567890",
                    "email": "sales@koloxohomes.com"
                },
                "created_at": "2025-11-17T10:00:00Z",
                "ingested_at": "2025-11-17T10:05:00Z"
            }
        }
    )


class ModuleAInputBatch(BaseModel):
    """
    Batch container for multiple products from a single ingestion operation
    """
    
    batch_id: str = Field(
        ...,
        description="Unique batch identifier"
    )
    
    source: InputSource = Field(
        ...,
        description="Data source for this batch"
    )
    
    ingestion_timestamp: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Batch ingestion timestamp (ISO 8601)"
    )
    
    total_products: int = Field(
        ...,
        ge=0,
        description="Total number of products in batch"
    )
    
    products: List[ModuleAStandardProduct] = Field(
        ...,
        description="List of standardized products"
    )
    
    validation_errors: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Validation errors encountered during ingestion"
    )
    
    metadata: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Additional batch metadata"
    )
    
    model_config = ConfigDict(
        use_enum_values=True,
        json_schema_extra={
            "example": {
                "batch_id": "INPUT-BATCH-2025-11-17-001",
                "source": "API - MOD1000",
                "ingestion_timestamp": "2025-11-17T10:00:00Z",
                "total_products": 1,
                "products": [],
                "validation_errors": [],
                "metadata": {
                    "api_version": "1.0",
                    "ingestion_duration_ms": 1250
                }
            }
        }
    )
