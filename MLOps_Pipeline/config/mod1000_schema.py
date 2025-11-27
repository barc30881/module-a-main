# MLOps_Pipeline/config/mod1000_schema.py
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List

class OwnerDetails(BaseModel):
    owner_name: str = Field(..., alias="Owner Name")
    phone_number: str = Field(..., alias="Phone Number")
    email_address: str = Field(..., alias="Email Address")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class FurnitureRoom(BaseModel):
    title: Optional[str] = Field(None, alias="TITLE")
    description: Optional[str] = Field(None, alias="DESCRIPTION")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class FurnitureDetails(BaseModel):
    living_room: Optional[FurnitureRoom] = Field(None, alias="Living Room")
    bedroom: Optional[FurnitureRoom] = Field(None, alias="Bedroom")
    kitchen: Optional[FurnitureRoom] = Field(None, alias="Kitchen")
    dining_room: Optional[FurnitureRoom] = Field(None, alias="Dining Room")
    balcony: Optional[FurnitureRoom] = Field(None, alias="Balcony")
    garden_yard: Optional[FurnitureRoom] = Field(None, alias="Garden/Yard")
    others: Optional[FurnitureRoom] = Field(None, alias="Others")
    storage: Optional[FurnitureRoom] = Field(None, alias="Storage")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class FloorPlanDetails(BaseModel):
    floor_plan: str = Field("", alias="Floor Plan")
    facilities: List[str] = Field(default_factory=list, alias="Facilities")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class LocationDetails(BaseModel):
    address: str = Field(..., alias="Address")
    map_location: str = Field(..., alias="Map Location")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class BuildingDetails(BaseModel):
    name: str = Field(..., alias="Name")
    image: str = Field("", alias="Image")
    description: str = Field("", alias="Description")
    map_location: str = Field(..., alias="Map Location")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class Gallery(BaseModel):
    balconies: List[str] = Field(default_factory=list, alias="Balconies")
    bedrooms: List[str] = Field(default_factory=list, alias="Bedrooms")
    bathrooms: List[str] = Field(default_factory=list, alias="Bathrooms")
    other_photos: List[str] = Field(default_factory=list, alias="Other Photos")
    exterior_images: List[str] = Field(default_factory=list, alias="Exterior Images")
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class MOD1000Property(BaseModel):
    # Required core fields
    user_id: str = Field(..., alias="User ID")
    property_id: str = Field(..., alias="Property ID")
    property_name: str = Field(..., alias="Property Name")
    approval_status: str = Field(..., alias="Approval Status")
    sale_type: str = Field(..., alias="Sale Type")
    furnished: bool = Field(..., alias="Furnished")
    available_from: str = Field(..., alias="Available From")
    price: float = Field(..., alias="Price")
    usd_price: str = Field(..., alias="USD Price")
    required_deposit: float = Field(..., alias="Required Deposit")
    price_negotiable: bool = Field(..., alias="Price Negotiable")
    reputed_profile: bool = Field(..., alias="Reputed Profile")
    property_type: str = Field(..., alias="Property Type")
    bedrooms: int = Field(..., alias="Bedrooms")
    bathrooms: int = Field(..., alias="Bathrooms")
    description: str = Field(..., alias="Description")
    brochure: str = Field(..., alias="Brochure")
    proof_of_ownership: str = Field(..., alias="Proof of Ownership")
    
    # Optional fields
    building_age: Optional[int] = Field(None, alias="Building Age")
    elevators: Optional[int] = Field(None, alias="Elevators")
    building_floor_number: Optional[int] = Field(None, alias="Building Floor Number")
    energy_type: Optional[str] = Field(None, alias="Energy Type")
    water_heating: Optional[str] = Field(None, alias="Water Heating")
    building_architecture: Optional[str] = Field(None, alias="Building Architecture")
    
    # Nested sections
    owner_details: OwnerDetails = Field(..., alias="Owner Details")
    floor_plan_details: FloorPlanDetails = Field(..., alias="Floor Plan Details")
    furniture_details: FurnitureDetails = Field(..., alias="Furniture Details")
    location_details: LocationDetails = Field(..., alias="Location Details")
    building_details: BuildingDetails = Field(..., alias="Building Details")
    gallery: Gallery = Field(..., alias="Gallery")
    
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

class MOD1000Input(BaseModel):
    """Root structure for MOD1000 dumps: list of properties."""
    properties: List[MOD1000Property]
    
    model_config = ConfigDict(populate_by_name=True, extra="ignore")