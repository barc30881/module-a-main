"""
Data Pipeline Service
ETL pipeline core logic for data processing.
"""
import logging
import pandas as pd
import json
from typing import Dict, Any, Union
from pathlib import Path
from sqlmodel import Session, select
from app.core.database import engine
from app.models.job import Job, JobStatus
from MLOps_Pipeline.src.data.json_processor import JSONProcessor
from MLOps_Pipeline.config.mod56_schema import MOD56Input

logger = logging.getLogger(__name__)

class DataPipeline:
    """Main data pipeline service for ETL operations."""
    
    def __init__(self):
        self.logger = logger
        self.json_processor = JSONProcessor()
    
    def extract(self, source: str) -> pd.DataFrame:
        """
        Extract data from source with validation.
        
        Supports multiple source types:
        - JSON file path (file://)
        - Job ID from database (job://)
        - Direct JSON string (json://)
        
        Args:
            source: Source identifier with protocol prefix
            
        Returns:
            DataFrame with extracted and validated data
            
        Raises:
            ValueError: If source is invalid or data validation fails
            FileNotFoundError: If file path doesn't exist
        """
        self.logger.info(f"Extracting data from: {source}")
        
        if not source:
            raise ValueError("Source cannot be empty")
        
        try:
            # Parse source type and extract data
            if source.startswith("file://"):
                data = self._extract_from_file(source[7:])
            elif source.startswith("job://"):
                data = self._extract_from_job(source[6:])
            elif source.startswith("json://"):
                data = self._extract_from_json_string(source[7:])
            else:
                # Default: treat as file path
                data = self._extract_from_file(source)
            
            # Validate data is not empty
            if data.empty:
                raise ValueError("Extracted data is empty")
            
            self.logger.info(f"Successfully extracted {len(data)} records")
            return data
            
        except Exception as e:
            self.logger.error(f"Extraction failed: {str(e)}")
            raise
    
    def _extract_from_file(self, file_path: str) -> pd.DataFrame:
        """Extract data from JSON file."""
        path = Path(file_path)
        
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        if not path.suffix == '.json':
            raise ValueError(f"Only JSON files are supported, got: {path.suffix}")
        
        with open(path, 'r') as f:
            json_data = json.load(f)
        
        # Validate against MOD56 schema
        validated_data = MOD56Input(**json_data)
        
        # Process to DataFrame with features
        return self.json_processor.process_mod56_json(json_data)
    
    def _extract_from_job(self, job_id: str) -> pd.DataFrame:
        """Extract data from completed job in database."""
        with Session(engine) as session:
            job = session.get(Job, job_id)
            
            if not job:
                raise ValueError(f"Job not found: {job_id}")
            
            if job.status != JobStatus.COMPLETED:
                raise ValueError(f"Job {job_id} is not completed (status: {job.status})")
            
            if not job.input_data:
                raise ValueError(f"Job {job_id} has no input data")
            
            # Parse input data JSON
            json_data = json.loads(job.input_data)
            
            # Validate and process
            validated_data = MOD56Input(**json_data)
            return self.json_processor.process_mod56_json(json_data)
    
    def _extract_from_json_string(self, json_string: str) -> pd.DataFrame:
        """Extract data from JSON string."""
        try:
            json_data = json.loads(json_string)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON string: {str(e)}")
        
        # Validate against MOD56 schema
        validated_data = MOD56Input(**json_data)
        
        # Process to DataFrame with features
        return self.json_processor.process_mod56_json(json_data)
    
    def transform(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Transform extracted data with feature engineering.
        
        Applies multiple transformations:
        - Data cleaning and normalization
        - Feature engineering (derived metrics)
        - Categorical encoding
        - Missing value handling
        - Outlier detection and handling
        
        Args:
            data: Raw extracted DataFrame
            
        Returns:
            Transformed DataFrame with engineered features
            
        Raises:
            ValueError: If data is invalid or transformation fails
        """
        self.logger.info(f"Transforming data: {len(data)} records")
        
        if data.empty:
            raise ValueError("Cannot transform empty DataFrame")
        
        try:
            df = data.copy()
            
            # 1. Data Cleaning
            df = self._clean_data(df)
            
            # 2. Feature Engineering
            df = self._engineer_features(df)
            
            # 3. Handle Missing Values
            df = self._handle_missing_values(df)
            
            # 4. Normalize Numerical Features
            df = self._normalize_features(df)
            
            # 5. Encode Categorical Features
            df = self._encode_categorical(df)
            
            self.logger.info(f"Transformation complete: {len(df)} records, {len(df.columns)} features")
            return df
            
        except Exception as e:
            self.logger.error(f"Transformation failed: {str(e)}")
            raise
    
    def _clean_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean data by removing duplicates and invalid records."""
        initial_count = len(df)
        
        # Remove duplicates based on product_id
        if 'product_id' in df.columns:
            df = df.drop_duplicates(subset=['product_id'], keep='first')
            
        # Remove records with invalid prices
        if 'selling_price' in df.columns:
            df = df[df['selling_price'] > 0]
        
        if 'cost_price' in df.columns:
            df = df[df['cost_price'] >= 0]
        
        # Remove records with negative stock
        if 'stock_quantity' in df.columns:
            df = df[df['stock_quantity'] >= 0]
        
        cleaned_count = len(df)
        if cleaned_count < initial_count:
            self.logger.info(f"Cleaned data: removed {initial_count - cleaned_count} invalid records")
        
        return df
    
    def _engineer_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Engineer new features from existing data."""
        # Profit margin (if not already calculated)
        if 'selling_price' in df.columns and 'cost_price' in df.columns and 'profit_margin' not in df.columns:
            df['profit_margin'] = (df['selling_price'] - df['cost_price']) / df['selling_price']
            df['profit_margin'] = df['profit_margin'].fillna(0)
        
        # Absolute profit
        if 'selling_price' in df.columns and 'cost_price' in df.columns:
            df['absolute_profit'] = df['selling_price'] - df['cost_price']
        
        # Stock status flags
        if 'stock_quantity' in df.columns and 'minimum_stock' in df.columns:
            df['low_stock'] = (df['stock_quantity'] <= df['minimum_stock']).astype(int)
            df['out_of_stock'] = (df['stock_quantity'] == 0).astype(int)
            df['stock_ratio'] = df['stock_quantity'] / (df['minimum_stock'] + 1)  # +1 to avoid division by zero
        
        # Price segments (only if we have enough data points)
        if 'selling_price' in df.columns and len(df) >= 4:
            try:
                df['price_segment'] = pd.qcut(df['selling_price'], q=4, labels=['low', 'medium', 'high', 'premium'], duplicates='drop')
            except (ValueError, TypeError):
                # Fall back to simple binning if qcut fails
                self.logger.warning("Unable to create price segments with qcut, using simple binning")
                median_price = df['selling_price'].median()
                df['price_segment'] = df['selling_price'].apply(
                    lambda x: 'high' if x > median_price else 'low'
                )
        
        # Discount flag
        if 'discount' in df.columns:
            df['has_discount'] = (df['discount'] > 0).astype(int)
        
        # Category popularity (count of products per category)
        if 'category' in df.columns:
            category_counts = df['category'].value_counts()
            df['category_product_count'] = df['category'].map(category_counts)
        
        # Name length (as a proxy for description detail)
        if 'name' in df.columns:
            df['name_length'] = df['name'].str.len()
            df['name_word_count'] = df['name'].str.split().str.len()
        
        self.logger.info(f"Engineered {len(df.columns) - len(df.columns)} new features")
        return df
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """Handle missing values with appropriate strategies."""
        # Fill numerical columns with median
        numerical_cols = df.select_dtypes(include=['float64', 'int64']).columns
        for col in numerical_cols:
            if df[col].isnull().any():
                median_value = df[col].median()
                df[col] = df[col].fillna(median_value)
                self.logger.debug(f"Filled {col} missing values with median: {median_value}")
        
        # Fill categorical columns with mode or 'unknown'
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        for col in categorical_cols:
            if df[col].isnull().any():
                if df[col].mode().empty:
                    df[col] = df[col].fillna('unknown')
                else:
                    mode_value = df[col].mode()[0]
                    df[col] = df[col].fillna(mode_value)
                    self.logger.debug(f"Filled {col} missing values with mode: {mode_value}")
        
        return df
    
    def _normalize_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize numerical features to [0, 1] range."""
        # Select numerical columns to normalize (exclude IDs and binary flags)
        exclude_cols = ['product_id', 'user_id', 'low_stock', 'out_of_stock', 'has_discount']
        numerical_cols = df.select_dtypes(include=['float64', 'int64']).columns
        cols_to_normalize = [col for col in numerical_cols if col not in exclude_cols and not col.endswith('_id')]
        
        for col in cols_to_normalize:
            col_min = df[col].min()
            col_max = df[col].max()
            
            # Only normalize if there's a range
            if col_max > col_min:
                df[f'{col}_normalized'] = (df[col] - col_min) / (col_max - col_min)
            else:
                # All values are the same (zero variance) - normalize to 0.5
                df[f'{col}_normalized'] = 0.5
                self.logger.debug(f"Column {col} has no variance (all values = {col_min}), normalized to 0.5")
        
        return df
    
    def _encode_categorical(self, df: pd.DataFrame) -> pd.DataFrame:
        """Encode categorical features using one-hot encoding for common categories."""
        # Get categorical columns
        categorical_cols = df.select_dtypes(include=['object']).columns
        
        # Exclude ID columns and very high cardinality columns
        exclude_cols = ['product_id', 'user_id', 'name']
        cols_to_encode = [col for col in categorical_cols if col not in exclude_cols]
        
        # One-hot encode with limited categories (top 10 per feature)
        for col in cols_to_encode:
            if col in df.columns:
                # Get top 10 categories
                top_categories = df[col].value_counts().head(10).index
                
                # Create dummy variables for top categories only
                for category in top_categories:
                    # Sanitize category name for column naming
                    safe_category = str(category).replace(' ', '_').replace('-', '_').lower()
                    # Remove special characters, keep only alphanumeric and underscore
                    safe_category = ''.join(c for c in safe_category if c.isalnum() or c == '_')
                    # Limit length to avoid excessively long column names
                    safe_category = safe_category[:50]
                    
                    df[f'{col}_{safe_category}'] = (df[col] == category).astype(int)
        
        return df
    
    def load(self, data: pd.DataFrame, destination: str) -> bool:
        """
        Load transformed data to destination with database persistence.
        
        Supports multiple destination types:
        - Database table (db://)
        - CSV file (file://)
        - Job result (job://)
        
        Args:
            data: Transformed DataFrame to load
            destination: Destination identifier with protocol prefix
            
        Returns:
            True if load successful, False otherwise
            
        Raises:
            ValueError: If destination is invalid or load fails
        """
        self.logger.info(f"Loading {len(data)} records to: {destination}")
        
        if data.empty:
            raise ValueError("Cannot load empty DataFrame")
        
        if not destination:
            raise ValueError("Destination cannot be empty")
        
        try:
            # Parse destination type and load data
            if destination.startswith("db://"):
                success = self._load_to_database(data, destination[5:])
            elif destination.startswith("file://"):
                success = self._load_to_file(data, destination[7:])
            elif destination.startswith("job://"):
                success = self._load_to_job(data, destination[6:])
            else:
                # Default: treat as database table name
                success = self._load_to_database(data, destination)
            
            if success:
                self.logger.info(f"Successfully loaded {len(data)} records to {destination}")
            else:
                self.logger.warning(f"Load completed with warnings for {destination}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Load failed: {str(e)}")
            raise
    
    def _load_to_database(self, df: pd.DataFrame, table_name: str) -> bool:
        """Load data to database table."""
        try:
            # Use SQLAlchemy to write to database
            # if_exists='append' to add to existing data
            # if_exists='replace' to overwrite table
            df.to_sql(
                name=table_name,
                con=engine,
                if_exists='append',
                index=False,
                chunksize=1000  # Write in chunks for better performance
            )
            
            self.logger.info(f"Loaded {len(df)} records to database table: {table_name}")
            return True
            
        except Exception as e:
            self.logger.error(f"Database load failed: {str(e)}")
            raise
    
    def _load_to_file(self, df: pd.DataFrame, file_path: str) -> bool:
        """Load data to CSV file."""
        try:
            path = Path(file_path)
            
            # Create directory if it doesn't exist
            path.parent.mkdir(parents=True, exist_ok=True)
            
            # Determine file format from extension
            if path.suffix == '.csv':
                df.to_csv(path, index=False)
            elif path.suffix == '.json':
                df.to_json(path, orient='records', indent=2)
            elif path.suffix == '.parquet':
                df.to_parquet(path, index=False)
            else:
                # Default to CSV
                df.to_csv(path, index=False)
            
            self.logger.info(f"Loaded {len(df)} records to file: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"File load failed: {str(e)}")
            raise
    
    def _load_to_job(self, df: pd.DataFrame, job_id: str) -> bool:
        """Load data as job result in database."""
        try:
            with Session(engine) as session:
                job = session.get(Job, job_id)
                
                if not job:
                    raise ValueError(f"Job not found: {job_id}")
                
                # Convert DataFrame to JSON for storage
                result_data = {
                    'record_count': len(df),
                    'feature_count': len(df.columns),
                    'features': df.columns.tolist(),
                    'summary_stats': df.describe().to_dict(),
                    'sample_records': df.head(5).to_dict(orient='records')
                }
                
                # Update job with results
                job.result_data = json.dumps(result_data)
                job.status = JobStatus.COMPLETED
                
                session.add(job)
                session.commit()
            
            self.logger.info(f"Loaded {len(df)} records to job: {job_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Job load failed: {str(e)}")
            raise
    
    def run_pipeline(self, source: str, destination: str) -> Dict[str, Any]:
        """
        Run complete ETL pipeline.
        
        Orchestrates the full pipeline:
        1. Extract data from source with validation
        2. Transform data with feature engineering
        3. Load data to destination
        
        Args:
            source: Source identifier (file://, job://, json://)
            destination: Destination identifier (db://, file://, job://)
            
        Returns:
            Dictionary with pipeline results including:
            - status: 'success' or 'error'
            - records_processed: Number of records
            - features_created: Number of features
            - execution_time: Time taken in seconds
        """
        import time
        start_time = time.time()
        
        self.logger.info(f"Starting data pipeline: {source} -> {destination}")
        
        try:
            # Extract
            self.logger.info("Step 1/3: Extracting data...")
            extracted_data = self.extract(source)
            records_extracted = len(extracted_data)
            
            # Transform
            self.logger.info("Step 2/3: Transforming data...")
            transformed_data = self.transform(extracted_data)
            features_created = len(transformed_data.columns)
            
            # Load
            self.logger.info("Step 3/3: Loading data...")
            success = self.load(transformed_data, destination)
            
            execution_time = time.time() - start_time
            
            result = {
                "status": "success",
                "success": success,
                "records_processed": records_extracted,
                "records_loaded": len(transformed_data),
                "features_created": features_created,
                "execution_time": round(execution_time, 2)
            }
            
            self.logger.info(f"Pipeline completed successfully in {execution_time:.2f}s")
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            error_result = {
                "status": "error",
                "error": str(e),
                "error_type": type(e).__name__,
                "execution_time": round(execution_time, 2)
            }
            
            self.logger.error(f"Pipeline failed after {execution_time:.2f}s: {e}")
            return error_result
