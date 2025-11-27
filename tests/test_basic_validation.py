"""
Basic validation tests for core functionality
"""
import pytest
from pathlib import Path
from MLOps_Pipeline.src.local_reader import LocalJSONReader
from MLOps_Pipeline.src.data.json_processor import JSONProcessor

def test_mod1000_sample_parsing():
    """Test that sample MOD1000 data can be parsed and processed"""
    reader = LocalJSONReader()
    processor = JSONProcessor()
    
    sample_file = Path(__file__).parent / "fixtures" / "sample_properties.json"
    if sample_file.exists():
        # Test reading
        data = reader.read_mod1000_validated(sample_file)
        assert len(data.properties) > 0
        
        # Test processing
        raw_data = reader.read_mod1000_json(sample_file)
        result = processor.process_mod1000_json(raw_data)
        
        # Check derived features
        assert 'price_per_bedroom' in result.columns
        assert 'has_parking' in result.columns
        
        # Validate specific calculations
        first_prop = result.iloc[0]
        if first_prop['bedrooms'] > 0:
            expected_ppb = first_prop['price'] / first_prop['bedrooms']
            assert abs(first_prop['price_per_bedroom'] - expected_ppb) < 0.01

def test_mod56_sample_parsing():
    """Test that sample MOD56 data can be parsed and processed"""
    reader = LocalJSONReader()
    processor = JSONProcessor()
    
    sample_file = Path(__file__).parent / "fixtures" / "sample.json"
    if sample_file.exists():
        # Test reading
        data = reader.read_mod56_validated(sample_file)
        assert len(data.products) > 0
        
        # Test processing
        raw_data = reader.read_mod56_json(sample_file)
        result = processor.process_mod56_json(raw_data)
        
        # Check key columns
        expected_cols = ['product_id', 'selling_price', 'cost_price', 'profit_margin']
        for col in expected_cols:
            assert col in result.columns

def test_mod56_defensive_parsing():
    """Test MOD56 defensive parsing for edge cases"""
    processor = JSONProcessor()
    
    # Test data with edge cases
    test_data = {
        "mod56_batch": "test_batch_001",
        "timestamp": "2024-01-15T10:00:00Z",
        "products": [
            {
                "product_id": "zero_price_test",
                "name": "Zero Price Product",
                "category": "electronics",
                "specifications": {"brand": "TestBrand"},
                "pricing": {
                    "cost_price": 100.0,
                    "selling_price": 0.0,  # Zero selling price
                    "currency": "EUR"
                },
                "inventory": {
                    "stock_quantity": 50,
                    "minimum_stock": 10,
                    "is_available": True
                },
                "created_at": "2024-01-15T09:00:00Z",
                "updated_at": "2024-01-15T09:00:00Z"
            }
        ]
    }
    
    # Should not raise division by zero
    result = processor.process_mod56_json(test_data)
    assert len(result) == 1
    assert result.iloc[0]['profit_margin'] == 0.0
    assert result.iloc[0]['high_profit_margin'] == False
