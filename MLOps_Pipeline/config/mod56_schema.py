from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import datetime

class ProductSpecifications(BaseModel):
    brand: Optional[str] = Field(None, alias="brand")
    model: Optional[str] = Field(None, alias="model")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class ProductPricing(BaseModel):
    cost_price: float = Field(..., alias="cost_price")
    selling_price: float = Field(..., alias="selling_price")
    currency: str = Field(..., alias="currency")
    discount: Optional[float] = Field(0.0, alias="discount")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class ProductInventory(BaseModel):
    stock_quantity: int = Field(..., alias="stock_quantity")
    minimum_stock: int = Field(..., alias="minimum_stock")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class MOD56Product(BaseModel):
    product_id: str = Field(..., alias="product_id")
    name: str = Field(..., alias="name")
    category: str = Field(..., alias="category")
    subcategory: Optional[str] = Field(None, alias="subcategory")
    specifications: ProductSpecifications = Field(..., alias="specifications")
    pricing: ProductPricing = Field(..., alias="pricing")
    inventory: ProductInventory = Field(..., alias="inventory")
    created_at: datetime = Field(..., alias="created_at")
    updated_at: datetime = Field(..., alias="updated_at")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class MOD56Input(BaseModel):
    mod56_batch: str = Field(..., alias="mod56_batch")
    timestamp: datetime = Field(..., alias="timestamp")
    products: List[MOD56Product] = Field(..., alias="products")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")
