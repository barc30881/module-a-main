"""
MOD API Integration module for MLOps pipeline.
Handles API calls to MOD1000 and MOD56 systems.
"""

import pandas as pd
import numpy as np
import requests
import json
from typing import Dict, List, Optional, Any
import logging
from datetime import datetime
import time
from config import Config

logger = logging.getLogger(__name__)

class MODAPIClient:
    """
    Client for interacting with MOD1000 and MOD56 APIs.
    Handles authentication, requests, and data transformation.
    """
    
    def __init__(self, base_url: str, api_token: str):
        """
        Initialize MOD API client.
        
        Args:
            base_url (str): Base URL for MOD APIs
            api_token (str): API authentication token
        """
        self.base_url = base_url.rstrip('/')
        self.api_token = api_token
        self.headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_token}',
            'X-Client-ID': 'mlops_pipeline'
        }
        self.config = Config()
        logger.info("MODAPIClient initialized")
    
    def make_api_request(self, endpoint: str, params: Dict = None, 
                        max_retries: int = 3) -> Dict[str, Any]:
        """
        Make API request with error handling and retries.
        
        Args:
            endpoint (str): API endpoint
            params (Dict): Query parameters
            max_retries (int): Maximum number of retries
            
        Returns:
            Dict[str, Any]: API response data
        """
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(max_retries):
            try:
                response = requests.get(
                    url, 
                    params=params, 
                    headers=self.headers,
                    timeout=30
                )
                
                if response.status_code == 200:
                    data = response.json()
                    if data.get('success', False):
                        logger.info(f"API request successful: {endpoint}")
                        return data
                    else:
                        error_msg = data.get('error', {}).get('message', 'Unknown error')
                        logger.error(f"API returned error: {error_msg}")
                        raise Exception(f"API Error: {error_msg}")
                
                elif response.status_code == 429:  # Rate limiting
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.warning(f"Rate limited. Waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue
                    
                else:
                    response.raise_for_status()
                    
            except requests.exceptions.RequestException as e:
                logger.error(f"API request failed (attempt {attempt + 1}): {str(e)}")
                if attempt == max_retries - 1:
                    raise
                time.sleep(1)
        
        raise Exception("Max retries exceeded for API request")
    
    def get_mod1000_properties(self, filters: Dict = None) -> pd.DataFrame:
        """
        Get property data from MOD1000 API.
        
        Args:
            filters (Dict): Filter parameters for the API
            
        Returns:
            pd.DataFrame: Property data as DataFrame
        """
        if filters is None:
            filters = {}
        
        logger.info("Fetching property data from MOD1000")
        
        try:
            data = self.make_api_request('/api/v1/mod92/properties', filters)
            properties = data.get('data', {}).get('properties', [])
            
            if not properties:
                logger.warning("No properties data returned from MOD1000")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(properties)
            
            # Flatten nested structures
            df = self._flatten_property_data(df)
            
            logger.info(f"Retrieved {len(df)} properties from MOD1000")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch MOD1000 properties: {str(e)}")
            raise
    
    def get_mod56_products(self, filters: Dict = None) -> pd.DataFrame:
        """
        Get product data from MOD56 API.
        
        Args:
            filters (Dict): Filter parameters for the API
            
        Returns:
            pd.DataFrame: Product data as DataFrame
        """
        if filters is None:
            filters = {}
        
        logger.info("Fetching product data from MOD56")
        
        try:
            data = self.make_api_request('/api/v1/mod92/products', filters)
            products = data.get('data', {}).get('products', [])
            
            if not products:
                logger.warning("No products data returned from MOD56")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(products)
            
            # Flatten nested structures
            df = self._flatten_product_data(df)
            
            logger.info(f"Retrieved {len(df)} products from MOD56")
            return df
            
        except Exception as e:
            logger.error(f"Failed to fetch MOD56 products: {str(e)}")
            raise
    
    def _flatten_property_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Flatten nested property data structure.
        
        Args:
            df (pd.DataFrame): Original property data
            
        Returns:
            pd.DataFrame: Flattened property data
        """
        df_flat = df.copy()
        
        # Flatten location data
        if 'location' in df_flat.columns:
            location_df = pd.json_normalize(df_flat['location'])
            location_df.columns = [f'location_{col}' for col in location_df.columns]
            df_flat = pd.concat([df_flat.drop('location', axis=1), location_df], axis=1)
        
        # Flatten specifications
        if 'specifications' in df_flat.columns:
            specs_df = pd.json_normalize(df_flat['specifications'])
            specs_df.columns = [f'specs_{col}' for col in specs_df.columns]
            df_flat = pd.concat([df_flat.drop('specifications', axis=1), specs_df], axis=1)
        
        # Flatten price
        if 'price' in df_flat.columns:
            price_df = pd.json_normalize(df_flat['price'])
            price_df.columns = [f'price_{col}' for col in price_df.columns]
            df_flat = pd.concat([df_flat.drop('price', axis=1), price_df], axis=1)
        
        return df_flat
    
    def _flatten_product_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Flatten nested product data structure.
        
        Args:
            df (pd.DataFrame): Original product data
            
        Returns:
            pd.DataFrame: Flattened product data
        """
        df_flat = df.copy()
        
        # Flatten specifications
        if 'specifications' in df_flat.columns:
            specs_df = pd.json_normalize(df_flat['specifications'])
            specs_df.columns = [f'specs_{col}' for col in specs_df.columns]
            df_flat = pd.concat([df_flat.drop('specifications', axis=1), specs_df], axis=1)
        
        # Flatten pricing
        if 'pricing' in df_flat.columns:
            pricing_df = pd.json_normalize(df_flat['pricing'])
            pricing_df.columns = [f'pricing_{col}' for col in pricing_df.columns]
            df_flat = pd.concat([df_flat.drop('pricing', axis=1), pricing_df], axis=1)
        
        # Flatten inventory
        if 'inventory' in df_flat.columns:
            inventory_df = pd.json_normalize(df_flat['inventory'])
            inventory_df.columns = [f'inventory_{col}' for col in inventory_df.columns]
            df_flat = pd.concat([df_flat.drop('inventory', axis=1), inventory_df], axis=1)
        
        # Flatten ecommerce details
        if 'ecommerce_details' in df_flat.columns:
            ecom_df = pd.json_normalize(df_flat['ecommerce_details'])
            ecom_df.columns = [f'ecom_{col}' for col in ecom_df.columns]
            df_flat = pd.concat([df_flat.drop('ecommerce_details', axis=1), ecom_df], axis=1)
        
        return df_flat
    
    def get_combined_data(self, property_filters: Dict = None, 
                         product_filters: Dict = None) -> pd.DataFrame:
        """
        Get combined data from both MOD1000 and MOD56.
        
        Args:
            property_filters (Dict): Filters for MOD1000
            product_filters (Dict): Filters for MOD56
            
        Returns:
            pd.DataFrame: Combined dataset
        """
        logger.info("Fetching combined data from MOD1000 and MOD56")
        
        try:
            # Get data from both APIs
            properties_df = self.get_mod1000_properties(property_filters)
            products_df = self.get_mod56_products(product_filters)
            
            if properties_df.empty and products_df.empty:
                logger.warning("No data received from either API")
                return pd.DataFrame()
            
            # Combine datasets (you might want to adjust this logic based on your needs)
            if not properties_df.empty and not products_df.empty:
                # Add source identifiers
                properties_df['data_source'] = 'mod1000'
                products_df['data_source'] = 'mod56'
                
                # Combine (this is a simple concatenation - adjust as needed)
                combined_df = pd.concat([properties_df, products_df], ignore_index=True)
                
            elif not properties_df.empty:
                combined_df = properties_df
                combined_df['data_source'] = 'mod1000'
                
            else:
                combined_df = products_df
                combined_df['data_source'] = 'mod56'
            
            logger.info(f"Combined dataset created with {len(combined_df)} records")
            return combined_df
            
        except Exception as e:
            logger.error(f"Failed to create combined dataset: {str(e)}")
            raise

class MODDataProcessor:
    """
    Processes data from MOD APIs for ML pipeline.
    """
    
    def __init__(self):
        self.config = Config()
        logger.info("MODDataProcessor initialized")
    
    def prepare_property_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare property data for ML training.
        
        Args:
            df (pd.DataFrame): Raw property data
            
        Returns:
            pd.DataFrame: Processed features
        """
        if df.empty:
            return df
        
        processed_df = df.copy()
        
        # Handle numeric features
        numeric_features = [
            'specs_area', 'specs_bedrooms', 'specs_bathrooms', 'specs_year_built',
            'price_amount'
        ]
        
        for feature in numeric_features:
            if feature in processed_df.columns:
                processed_df[feature] = pd.to_numeric(processed_df[feature], errors='coerce')
        
        # Handle categorical features
        categorical_features = [
            'property_type', 'price_period', 'status', 'location_city', 'location_state'
        ]
        
        for feature in categorical_features:
            if feature in processed_df.columns:
                processed_df[feature] = processed_df[feature].astype('category')
        
        # Create derived features
        if 'price_amount' in processed_df.columns and 'specs_area' in processed_df.columns:
            processed_df['price_per_sqft'] = processed_df['price_amount'] / processed_df['specs_area']
            processed_df['price_per_sqft'] = processed_df['price_per_sqft'].replace([np.inf, -np.inf], np.nan)
        
        logger.info(f"Processed {len(processed_df)} property records")
        return processed_df
    
    def prepare_product_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prepare product data for ML training.
        
        Args:
            df (pd.DataFrame): Raw product data
            
        Returns:
            pd.DataFrame: Processed features
        """
        if df.empty:
            return df
        
        processed_df = df.copy()
        
        # Handle numeric features
        numeric_features = [
            'pricing_cost_price', 'pricing_selling_price', 'pricing_discount',
            'inventory_stock_quantity', 'inventory_minimum_stock', 'inventory_reserved_quantity'
        ]
        
        for feature in numeric_features:
            if feature in processed_df.columns:
                processed_df[feature] = pd.to_numeric(processed_df[feature], errors='coerce')
        
        # Handle categorical features
        categorical_features = [
            'category', 'subcategory', 'status', 'specs_brand', 'specs_color', 'specs_material'
        ]
        
        for feature in categorical_features:
            if feature in processed_df.columns:
                processed_df[feature] = processed_df[feature].astype('category')
        
        # Create derived features
        if 'pricing_selling_price' in processed_df.columns and 'pricing_cost_price' in processed_df.columns:
            processed_df['profit_margin'] = (
                (processed_df['pricing_selling_price'] - processed_df['pricing_cost_price']) / 
                processed_df['pricing_selling_price']
            )
            processed_df['profit_margin'] = processed_df['profit_margin'].replace([np.inf, -np.inf], np.nan)
        
        if 'inventory_stock_quantity' in processed_df.columns and 'inventory_minimum_stock' in processed_df.columns:
            processed_df['stock_ratio'] = processed_df['inventory_stock_quantity'] / processed_df['inventory_minimum_stock']
            processed_df['stock_ratio'] = processed_df['stock_ratio'].replace([np.inf, -np.inf], np.nan)
        
        logger.info(f"Processed {len(processed_df)} product records")
        return processed_df

# Example usage
if __name__ == "__main__":
    # Initialize API client
    api_client = MODAPIClient(
        base_url="https://api.webcastle.com",
        api_token="your_api_token_here"
    )
    
    # Fetch data with filters
    property_filters = {
        'status': 'pending',
        'date_from': '2024-01-01',
        'limit': 100
    }
    
    product_filters = {
        'status': 'available',
        'category': 'furniture',
        'limit': 100
    }
    
    try:
        # Get combined data
        combined_data = api_client.get_combined_data(property_filters, product_filters)
        print(f"Retrieved {len(combined_data)} records")
        
        # Process data
        processor = MODDataProcessor()
        processed_data = processor.prepare_property_features(combined_data)
        print(f"Processed data shape: {processed_data.shape}")
        
    except Exception as e:
        print(f"Error: {e}")