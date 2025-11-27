"""
Services Tests
Test cases for business logic services.
"""
import pytest
import pandas as pd
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from app.services.data_pipeline import DataPipeline
from app.models.job import Job, JobStatus

# Test fixtures
@pytest.fixture
def sample_mod56_data():
    """Sample MOD56 data for testing."""
    return {
        "mod56_batch": "test_batch_001",
        "timestamp": "2024-01-15T10:00:00Z",
        "products": [
            {
                "product_id": "prod_001",
                "name": "Test Product 1",
                "category": "electronics",
                "subcategory": "phones",
                "specifications": {
                    "brand": "TestBrand",
                    "model": "TestModel"
                },
                "pricing": {
                    "cost_price": 100.0,
                    "selling_price": 150.0,
                    "currency": "USD",
                    "discount": 10.0
                },
                "inventory": {
                    "stock_quantity": 50,
                    "minimum_stock": 10
                },
                "created_at": "2024-01-15T09:00:00Z",
                "updated_at": "2024-01-15T09:00:00Z"
            },
            {
                "product_id": "prod_002",
                "name": "Test Product 2",
                "category": "electronics",
                "subcategory": "laptops",
                "specifications": {
                    "brand": "TestBrand2",
                    "model": "TestModel2"
                },
                "pricing": {
                    "cost_price": 500.0,
                    "selling_price": 800.0,
                    "currency": "USD",
                    "discount": 0.0
                },
                "inventory": {
                    "stock_quantity": 5,
                    "minimum_stock": 10
                },
                "created_at": "2024-01-15T09:00:00Z",
                "updated_at": "2024-01-15T09:00:00Z"
            }
        ]
    }

@pytest.fixture
def sample_dataframe():
    """Sample DataFrame for testing."""
    return pd.DataFrame({
        'product_id': ['prod_001', 'prod_002'],
        'name': ['Test Product 1', 'Test Product 2'],
        'category': ['electronics', 'electronics'],
        'selling_price': [150.0, 800.0],
        'cost_price': [100.0, 500.0],
        'stock_quantity': [50, 5],
        'minimum_stock': [10, 10],
        'discount': [10.0, 0.0]
    })

@pytest.fixture
def pipeline():
    """Create DataPipeline instance."""
    return DataPipeline()

# Initialization Tests
def test_data_pipeline_initialization(pipeline):
    """Test DataPipeline initialization."""
    assert pipeline is not None
    assert hasattr(pipeline, 'logger')
    assert hasattr(pipeline, 'json_processor')

def test_pipeline_methods_exist(pipeline):
    """Test that pipeline methods exist."""
    assert hasattr(pipeline, 'extract')
    assert hasattr(pipeline, 'transform')
    assert hasattr(pipeline, 'load')
    assert hasattr(pipeline, 'run_pipeline')

# Extract Tests
class TestExtract:
    """Test suite for extract method."""
    
    def test_extract_from_file(self, pipeline, sample_mod56_data):
        """Test extraction from JSON file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(sample_mod56_data, f)
            temp_path = f.name
        
        try:
            result = pipeline.extract(f"file://{temp_path}")
            assert isinstance(result, pd.DataFrame)
            assert not result.empty
            assert len(result) == 2  # Two products
        finally:
            Path(temp_path).unlink()
    
    def test_extract_from_file_without_protocol(self, pipeline, sample_mod56_data):
        """Test extraction from file path without protocol."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(sample_mod56_data, f)
            temp_path = f.name
        
        try:
            result = pipeline.extract(temp_path)
            assert isinstance(result, pd.DataFrame)
            assert not result.empty
        finally:
            Path(temp_path).unlink()
    
    def test_extract_from_json_string(self, pipeline, sample_mod56_data):
        """Test extraction from JSON string."""
        json_string = json.dumps(sample_mod56_data)
        result = pipeline.extract(f"json://{json_string}")
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) == 2
    
    def test_extract_file_not_found(self, pipeline):
        """Test extraction from non-existent file."""
        with pytest.raises(FileNotFoundError):
            pipeline.extract("file:///nonexistent/file.json")
    
    def test_extract_invalid_json_file(self, pipeline):
        """Test extraction from invalid JSON file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("invalid json")
            temp_path = f.name
        
        try:
            with pytest.raises(Exception):  # Should raise JSON decode error
                pipeline.extract(f"file://{temp_path}")
        finally:
            Path(temp_path).unlink()
    
    def test_extract_empty_source(self, pipeline):
        """Test extraction with empty source."""
        with pytest.raises(ValueError, match="Source cannot be empty"):
            pipeline.extract("")
    
    def test_extract_non_json_file(self, pipeline):
        """Test extraction from non-JSON file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            f.write("test")
            temp_path = f.name
        
        try:
            with pytest.raises(ValueError, match="Only JSON files are supported"):
                pipeline.extract(f"file://{temp_path}")
        finally:
            Path(temp_path).unlink()

# Transform Tests
class TestTransform:
    """Test suite for transform method."""
    
    def test_transform_basic(self, pipeline, sample_dataframe):
        """Test basic transformation."""
        result = pipeline.transform(sample_dataframe)
        
        assert isinstance(result, pd.DataFrame)
        assert not result.empty
        assert len(result) == len(sample_dataframe)
        assert len(result.columns) >= len(sample_dataframe.columns)
    
    def test_transform_creates_profit_margin(self, pipeline, sample_dataframe):
        """Test that transformation creates profit margin feature."""
        result = pipeline.transform(sample_dataframe)
        
        assert 'profit_margin' in result.columns or 'absolute_profit' in result.columns
    
    def test_transform_creates_stock_features(self, pipeline, sample_dataframe):
        """Test that transformation creates stock-related features."""
        result = pipeline.transform(sample_dataframe)
        
        assert 'low_stock' in result.columns
        assert 'out_of_stock' in result.columns
    
    def test_transform_handles_missing_values(self, pipeline):
        """Test that transformation handles missing values."""
        df_with_nulls = pd.DataFrame({
            'product_id': ['prod_001', 'prod_002'],
            'selling_price': [150.0, None],
            'cost_price': [100.0, 200.0],
            'category': ['electronics', None]
        })
        
        result = pipeline.transform(df_with_nulls)
        
        # Check that no nulls remain in critical columns
        assert result['selling_price'].isnull().sum() == 0
    
    def test_transform_removes_duplicates(self, pipeline):
        """Test that transformation removes duplicates."""
        df_with_dupes = pd.DataFrame({
            'product_id': ['prod_001', 'prod_001', 'prod_002'],
            'selling_price': [150.0, 150.0, 800.0],
            'cost_price': [100.0, 100.0, 500.0],
            'stock_quantity': [50, 50, 5],
            'minimum_stock': [10, 10, 10]
        })
        
        result = pipeline.transform(df_with_dupes)
        
        assert len(result) == 2  # Should have 2 unique products
    
    def test_transform_removes_invalid_prices(self, pipeline):
        """Test that transformation removes records with invalid prices."""
        df_with_invalid = pd.DataFrame({
            'product_id': ['prod_001', 'prod_002', 'prod_003'],
            'selling_price': [150.0, 0.0, 300.0],  # prod_002 has invalid price
            'cost_price': [100.0, 50.0, -10.0],    # prod_003 has negative cost
            'stock_quantity': [50, 30, 20],
            'minimum_stock': [10, 10, 10]
        })
        
        result = pipeline.transform(df_with_invalid)
        
        # Should only have prod_001 (valid prices)
        assert len(result) == 1
        assert result['product_id'].iloc[0] == 'prod_001'
    
    def test_transform_empty_dataframe(self, pipeline):
        """Test that transformation fails on empty DataFrame."""
        empty_df = pd.DataFrame()
        
        with pytest.raises(ValueError, match="Cannot transform empty DataFrame"):
            pipeline.transform(empty_df)

# Load Tests
class TestLoad:
    """Test suite for load method."""
    
    def test_load_to_file_csv(self, pipeline, sample_dataframe):
        """Test loading to CSV file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            dest_path = Path(tmpdir) / "output.csv"
            
            success = pipeline.load(sample_dataframe, f"file://{dest_path}")
            
            assert success is True
            assert dest_path.exists()
            
            # Verify content
            loaded_df = pd.read_csv(dest_path)
            assert len(loaded_df) == len(sample_dataframe)
    
    def test_load_to_file_json(self, pipeline, sample_dataframe):
        """Test loading to JSON file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            dest_path = Path(tmpdir) / "output.json"
            
            success = pipeline.load(sample_dataframe, f"file://{dest_path}")
            
            assert success is True
            assert dest_path.exists()
    
    def test_load_creates_directory(self, pipeline, sample_dataframe):
        """Test that load creates directory if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            dest_path = Path(tmpdir) / "subdir" / "output.csv"
            
            success = pipeline.load(sample_dataframe, f"file://{dest_path}")
            
            assert success is True
            assert dest_path.exists()
    
    def test_load_empty_dataframe(self, pipeline):
        """Test that load fails on empty DataFrame."""
        empty_df = pd.DataFrame()
        
        with pytest.raises(ValueError, match="Cannot load empty DataFrame"):
            pipeline.load(empty_df, "file:///tmp/test.csv")
    
    def test_load_empty_destination(self, pipeline, sample_dataframe):
        """Test that load fails with empty destination."""
        with pytest.raises(ValueError, match="Destination cannot be empty"):
            pipeline.load(sample_dataframe, "")

# Integration Tests
class TestRunPipeline:
    """Test suite for complete pipeline execution."""
    
    def test_run_pipeline_file_to_file(self, pipeline, sample_mod56_data):
        """Test complete pipeline from file to file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create source file
            source_path = Path(tmpdir) / "input.json"
            with open(source_path, 'w') as f:
                json.dump(sample_mod56_data, f)
            
            # Set destination
            dest_path = Path(tmpdir) / "output.csv"
            
            # Run pipeline
            result = pipeline.run_pipeline(
                f"file://{source_path}",
                f"file://{dest_path}"
            )
            
            assert result['status'] == 'success'
            assert result['success'] is True
            assert result['records_processed'] > 0
            assert result['features_created'] > 0
            assert 'execution_time' in result
            assert dest_path.exists()
    
    def test_run_pipeline_json_to_file(self, pipeline, sample_mod56_data):
        """Test pipeline from JSON string to file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            json_string = json.dumps(sample_mod56_data)
            dest_path = Path(tmpdir) / "output.csv"
            
            result = pipeline.run_pipeline(
                f"json://{json_string}",
                f"file://{dest_path}"
            )
            
            assert result['status'] == 'success'
            assert dest_path.exists()
    
    def test_run_pipeline_with_error(self, pipeline):
        """Test pipeline handles errors gracefully."""
        result = pipeline.run_pipeline(
            "file:///nonexistent/file.json",
            "file:///tmp/output.csv"
        )
        
        assert result['status'] == 'error'
        assert 'error' in result
        assert 'error_type' in result
        assert 'execution_time' in result
