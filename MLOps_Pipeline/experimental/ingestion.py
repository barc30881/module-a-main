"""
Data ingestion module for MLOps pipeline.
Handles data collection from various sources.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union, Any
from pathlib import Path
import requests
import time

from config.settings import config
from src.utils.logger import logger
from src.utils.helpers import save_artifact, validate_dataframe
from src.api.mod_integration import MODAPIClient
from src.api.excel_handler import ExcelHandler

class DataIngestion:
    """
    Handles data ingestion from multiple sources.
    """
    
    def __init__(self, use_mod_api: bool = False):
        """
        Initialize data ingestion.
        
        Args:
            use_mod_api (bool): Whether to enable MOD API integration
        """
        self.config = config
        self.excel_handler = ExcelHandler()
        self.mod_client = None
        
        if use_mod_api:
            self.mod_client = MODAPIClient(
                base_url=config.api.MOD_BASE_URL,
                api_token=config.api.MOD_API_TOKEN
            )
        
        logger.info("DataIngestion initialized")
    
    def load_excel(self, file_path: str, 
                   sheet_name: Union[str, int, List] = None,
                   required_columns: Dict[str, List[str]] = None,
                   **kwargs) -> Dict[str, pd.DataFrame]:
        """
        Load data from Excel file.
        
        Args:
            file_path (str): Path to Excel file
            sheet_name: Sheet name or list of sheets
            required_columns (Dict): Required columns per sheet
            **kwargs: Additional arguments for pandas
            
        Returns:
            Dict[str, pd.DataFrame]: Dictionary of sheet DataFrames
        """
        try:
            logger.info(f"Loading Excel file: {file_path}")
            
            data = self.excel_handler.read_excel(
                file_path, sheet_name, required_columns, **kwargs
            )
            
            logger.info(f"Successfully loaded {len(data)} sheets from {file_path}")
            return data
            
        except Exception as e:
            logger.error(f"Error loading Excel file {file_path}: {str(e)}")
            raise
    
    def load_mod1000_data(self, filters: Dict[str, Any] = None) -> pd.DataFrame:
        """
        Load property data from MOD1000 API.
        
        Args:
            filters (Dict): API filter parameters
            
        Returns:
            pd.DataFrame: Property data
        """
        if not self.mod_client:
            raise ValueError("MOD API client not initialized")
        
        try:
            logger.info("Loading data from MOD1000 API")
            df = self.mod_client.get_mod1000_properties(filters)
            
            if df.empty:
                logger.warning("No data received from MOD1000")
            
            return df
            
        except Exception as e:
            logger.error(f"Error loading MOD1000 data: {str(e)}")
            raise
    
    def load_mod56_data(self, filters: Dict[str, Any] = None) -> pd.DataFrame:
        """
        Load product data from MOD56 API.
        
        Args:
            filters (Dict): API filter parameters
            
        Returns:
            pd.DataFrame: Product data
        """
        if not self.mod_client:
            raise ValueError("MOD API client not initialized")
        
        try:
            logger.info("Loading data from MOD56 API")
            df = self.mod_client.get_mod56_products(filters)
            
            if df.empty:
                logger.warning("No data received from MOD56")
            
            return df
            
        except Exception as e:
            logger.error(f"Error loading MOD56 data: {str(e)}")
            raise
    
    def load_combined_mod_data(self, 
                              property_filters: Dict[str, Any] = None,
                              product_filters: Dict[str, Any] = None) -> pd.DataFrame:
        """
        Load combined data from both MOD APIs.
        
        Args:
            property_filters (Dict): MOD1000 filters
            product_filters (Dict): MOD56 filters
            
        Returns:
            pd.DataFrame: Combined dataset
        """
        if not self.mod_client:
            raise ValueError("MOD API client not initialized")
        
        try:
            logger.info("Loading combined data from MOD APIs")
            df = self.mod_client.get_combined_data(property_filters, product_filters)
            
            if df.empty:
                logger.warning("No data received from MOD APIs")
            
            return df
            
        except Exception as e:
            logger.error(f"Error loading combined MOD data: {str(e)}")
            raise
    
    def load_csv(self, file_path: str, **kwargs) -> pd.DataFrame:
        """
        Load data from CSV file.
        
        Args:
            file_path (str): Path to CSV file
            **kwargs: Additional arguments for pandas
            
        Returns:
            pd.DataFrame: Loaded data
        """
        try:
            logger.info(f"Loading CSV file: {file_path}")
            df = pd.read_csv(file_path, **kwargs)
            logger.info(f"Successfully loaded CSV with shape: {df.shape}")
            return df
            
        except Exception as e:
            logger.error(f"Error loading CSV file {file_path}: {str(e)}")
            raise
    
    def generate_sample_data(self, n_samples: int = 1000) -> pd.DataFrame:
        """
        Generate sample data for testing.
        
        Args:
            n_samples (int): Number of samples
            
        Returns:
            pd.DataFrame: Generated data
        """
        np.random.seed(self.config.data.RANDOM_STATE)
        
        data = {
            'feature1': np.random.normal(0, 1, n_samples),
            'feature2': np.random.normal(5, 2, n_samples),
            'feature3': np.random.randint(0, 10, n_samples),
            'feature4': np.random.choice(['A', 'B', 'C'], n_samples),
            'target': np.random.randint(0, 2, n_samples)
        }
        
        df = pd.DataFrame(data)
        logger.info(f"Generated sample data with {n_samples} samples")
        return df
    
    def save_data(self, df: pd.DataFrame, filename: str, 
                  format: str = 'csv', **kwargs) -> str:
        """
        Save data to file.
        
        Args:
            df (pd.DataFrame): Data to save
            filename (str): Output filename
            format (str): File format
            **kwargs: Additional arguments
            
        Returns:
            str: Path to saved file
        """
        try:
            if format == 'csv':
                file_path = Path(self.config.data.RAW_DATA_PATH) / f"{filename}.csv"
                df.to_csv(file_path, index=False, **kwargs)
            elif format == 'excel':
                file_path = Path(self.config.data.RAW_DATA_PATH) / f"{filename}.xlsx"
                self.excel_handler.write_excel({'data': df}, file_path, **kwargs)
            elif format == 'parquet':
                file_path = Path(self.config.data.RAW_DATA_PATH) / f"{filename}.parquet"
                df.to_parquet(file_path, index=False, **kwargs)
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            logger.info(f"Data saved to {file_path}")
            return str(file_path)
            
        except Exception as e:
            logger.error(f"Error saving data: {str(e)}")
            raise

# Example usage
if __name__ == "__main__":
    ingestion = DataIngestion(use_mod_api=True)
    
    # Load from Excel
    excel_data = ingestion.load_excel("sample_data.xlsx")
    
    # Load from MOD APIs
    try:
        mod_data = ingestion.load_combined_mod_data()
        print(f"Loaded {len(mod_data)} records from MOD APIs")
    except Exception as e:
        print(f"MOD API error: {e}")
    
    # Generate sample data
    sample_data = ingestion.generate_sample_data(1000)
    ingestion.save_data(sample_data, "sample_dataset", "csv")