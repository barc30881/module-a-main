import pandas as pd
from typing import Dict, List, Any
import logging
from MLOps_Pipeline.config.mod1000_schema import MOD1000Input
from MLOps_Pipeline.config.mod56_schema import MOD56Input

logger = logging.getLogger(__name__)

class JSONProcessor:
    """Processes JSON data and extracts features for ML models"""
    
    def __init__(self):
        self.logger = logger
    
    def process_mod1000_json(self, json_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Process MOD1000 JSON and extract features for real estate optimization"""
        try:
            # Validate against schema - note: input is now a list of properties
            validated_data = MOD1000Input(properties=json_data)
            
            features = []
            for property in validated_data.properties:
                property_features = {
                    # Core identification
                    'property_id': property.property_id,
                    'user_id': property.user_id,
                    'property_name': property.property_name,
                    
                    # Pricing features
                    'price': property.price,
                    'price_per_bedroom': property.price / property.bedrooms if property.bedrooms > 0 else property.price,
                    'required_deposit': property.required_deposit,
                    'price_negotiable': property.price_negotiable,
                    'usd_price_clean': self._parse_usd_price(property.usd_price),
                    
                    # Property characteristics
                    'property_type': property.property_type,
                    'sale_type': property.sale_type,
                    'furnished': property.furnished,
                    'bedrooms': property.bedrooms,
                    'bathrooms': property.bathrooms,
                    'building_age': property.building_age,
                    'elevators': property.elevators,
                    'building_floor_number': property.building_floor_number,
                    'energy_type': property.energy_type,
                    'water_heating': property.water_heating,
                    'building_architecture': property.building_architecture,
                    
                    # Location features
                    'location_address': property.location_details.address,
                    'has_city_center': 'city center' in property.location_details.address.lower() or 'city centre' in property.location_details.address.lower(),
                    'has_mikocheni': 'mikocheni' in property.location_details.address.lower(),
                    
                    # Amenities and facilities
                    'facilities_count': len(property.floor_plan_details.facilities),
                    'has_parking': 'parking' in [f.lower() for f in property.floor_plan_details.facilities],
                    'has_gym': 'gym' in [f.lower() for f in property.floor_plan_details.facilities],
                    'has_pool': 'swimming pool' in [f.lower() for f in property.floor_plan_details.facilities],
                    
                    # Furniture and description features
                    'description_length': len(property.description),
                    'has_living_room': property.furniture_details.living_room is not None,
                    'has_balcony': property.furniture_details.balcony is not None,
                    'has_garden': property.furniture_details.garden_yard is not None,
                    
                    # Quality indicators
                    'reputed_profile': property.reputed_profile,
                    'approval_status': property.approval_status,
                    'furnished_quality_score': self._calculate_furnished_quality(property.furniture_details),
                    
                    # Text analysis features
                    'luxury_keywords_count': self._count_luxury_keywords(property.description),
                    'modern_keywords_count': self._count_modern_keywords(property.description),
                    'has_generator': 'generator' in property.description.lower(),
                    'has_view': 'view' in property.description.lower(),
                }
                features.append(property_features)
            
            return pd.DataFrame(features)
            
        except Exception as e:
            self.logger.error(f"Error processing MOD1000 JSON: {str(e)}", exc_info=True)
            raise
    
    def process_mod56_json(self, json_data: Dict[str, Any]) -> pd.DataFrame:
        """Process MOD56 JSON and extract features for e-commerce optimization"""
        try:
            # Validate against schema
            validated_data = MOD56Input(**json_data)
            
            features = []
            for product in validated_data.products:
                # Safe division guard
                sp = product.pricing.selling_price
                profit_margin = (sp - product.pricing.cost_price) / sp if sp else 0.0
                
                product_features = {
                    'product_id': product.product_id,
                    'name': product.name,
                    'category': product.category,
                    'subcategory': product.subcategory,
                    'selling_price': sp,
                    'cost_price': product.pricing.cost_price,
                    'profit_margin': profit_margin,
                    'discount_rate': product.pricing.discount,
                    'stock_quantity': product.inventory.stock_quantity,
                    'min_stock': product.inventory.minimum_stock,
                    'stock_ratio': product.inventory.stock_quantity / product.inventory.minimum_stock if product.inventory.minimum_stock else 0,
                    'low_stock_alert': product.inventory.stock_quantity < product.inventory.minimum_stock,
                    'high_profit_margin': profit_margin > 0.4,
                    'brand': product.specifications.brand or 'unknown'
                }
                features.append(product_features)
            
            return pd.DataFrame(features)
            
        except Exception as e:
            self.logger.error(f"Error processing MOD56 JSON: {str(e)}", exc_info=True)
            raise
    
    def _parse_usd_price(self, usd_price: str) -> float:
        """Defensively parse USD price string"""
        if not usd_price:
            return 0.0
        try:
            cleaned = usd_price.replace('USD', '').replace('$', '').replace(',', '').strip()
            numbers = [float(x) for x in cleaned.split() if self._is_float(x)]
            return numbers[0] if numbers else 0.0
        except (ValueError, AttributeError, IndexError):
            return 0.0
    
    def _is_float(self, value: str) -> bool:
        """Check if string can be converted to float"""
        try:
            float(value)
            return True
        except ValueError:
            return False
    
    def _calculate_furnished_quality(self, furniture: Any) -> float:
        """Calculate furnished quality score based on furniture details"""
        score = 0.0
        rooms_with_details = 0
        
        if furniture.living_room and furniture.living_room.description:
            score += 0.3
            rooms_with_details += 1
        if furniture.bedroom and furniture.bedroom.description:
            score += 0.3
            rooms_with_details += 1
        if furniture.kitchen and furniture.kitchen.description:
            score += 0.2
            rooms_with_details += 1
        if furniture.balcony and furniture.balcony.description:
            score += 0.1
            rooms_with_details += 1
        if furniture.dining_room and furniture.dining_room.description:
            score += 0.1
            rooms_with_details += 1
        
        if rooms_with_details >= 3:
            score += 0.2
        
        return min(1.0, score)
    
    def _count_luxury_keywords(self, description: str) -> int:
        """Count luxury-related keywords in description"""
        luxury_words = ['luxury', 'premium', 'elegant', 'exclusive', 'high-end', 'stunning', 'beautiful', 'spacious']
        return sum(1 for word in luxury_words if word in description.lower())
    
    def _count_modern_keywords(self, description: str) -> int:
        """Count modern-related keywords in description"""
        modern_words = ['modern', 'contemporary', 'new', 'recent', 'updated', 'renovated', 'top-quality']
        return sum(1 for word in modern_words if word in description.lower())