"""
Tests for Celery worker tasks
"""
import pytest
import logging
from unittest.mock import patch, MagicMock
from worker.tasks import process_mod56_to_mod80
import pandas as pd


class TestWorkerTasks:
    """Test cases for worker tasks"""
    
    @patch('worker.tasks.JSONProcessor')
    @patch('worker.tasks._store_results')
    def test_process_mod56_to_mod80_success(self, mock_store, mock_processor):
        """Test successful MOD56 to MOD80 processing"""
        # Setup mock
        mock_processor_instance = MagicMock()
        mock_processor.return_value = mock_processor_instance
        mock_processor_instance.process_mod56_json.return_value = pd.DataFrame({
            'product_id': ['test_001'],
            'name': ['Test Product']
        })
        
        # Test data
        job_id = "test_job_123"
        mod56_data = {
            "mod56_batch": "batch_001",
            "timestamp": "2024-01-15T10:00:00Z",
            "products": [
                {
                    "product_id": "test_001",
                    "name": "Test Product",
                    "category": "electronics",
                    "specifications": {"brand": "TestBrand"},
                    "pricing": {
                        "cost_price": 100.0,
                        "selling_price": 150.0,
                        "currency": "USD"
                    },
                    "inventory": {
                        "stock_quantity": 50,
                        "minimum_stock": 10
                    },
                    "created_at": "2024-01-15T09:00:00Z",
                    "updated_at": "2024-01-15T09:00:00Z"
                }
            ]
        }
        
        # Execute (note: this would normally be .delay() in real usage)
        # For testing, we call it directly
        result = process_mod56_to_mod80(job_id, mod56_data)
        
        # Assertions
        assert result['job_id'] == job_id
        assert result['status'] == 'completed'
        assert result['products_processed'] == 1
        assert 'output' in result
        
        # Verify mock calls
        mock_processor_instance.process_mod56_json.assert_called_once()
        mock_store.assert_called_once()
    
    def test_process_mod56_to_mod80_invalid_data(self):
        """Test with invalid MOD56 data"""
        job_id = "test_job_456"
        invalid_data = {
            "invalid": "schema"
        }
        
        with pytest.raises(Exception):
            process_mod56_to_mod80(job_id, invalid_data)
    
    def test_process_mod56_to_mod80_missing_products(self):
        """Test with missing products field"""
        job_id = "test_job_789"
        mod56_data = {
            "mod56_batch": "batch_001",
            "timestamp": "2024-01-15T10:00:00Z"
            # Missing 'products' field
        }
        
        with pytest.raises(Exception):
            process_mod56_to_mod80(job_id, mod56_data)


class TestCallbackTask:
    """Test cases for CallbackTask"""
    
    def test_on_failure(self, caplog):
        """Test failure callback logs error"""
        from worker.tasks import CallbackTask
        
        task = CallbackTask()
        exc = Exception("Test error")
        
        with caplog.at_level(logging.ERROR):
            task.on_failure(exc, "task-123", (), {}, None)
        
        assert "task-123" in caplog.text
        assert "failed" in caplog.text
    
    def test_on_success(self, caplog):
        """Test success callback logs completion"""
        from worker.tasks import CallbackTask
        
        task = CallbackTask()
        
        with caplog.at_level(logging.INFO):
            task.on_success({"result": "ok"}, "task-456", (), {})
        
        assert "task-456" in caplog.text
        assert "completed successfully" in caplog.text


class TestFormatMOD80Output:
    """Test cases for _format_mod80_output"""
    
    def test_format_mod80_output_success(self):
        """Test successful MOD80 output formatting"""
        from worker.tasks import _format_mod80_output
        from MLOps_Pipeline.config.mod56_schema import MOD56Input
        
        # Create test input
        mod56_data = {
            "mod56_batch": "batch_001",
            "timestamp": "2024-01-15T10:00:00Z",
            "products": [
                {
                    "product_id": "test_001",
                    "name": "Test Product",
                    "category": "electronics",
                    "specifications": {"brand": "TestBrand"},
                    "pricing": {
                        "cost_price": 100.0,
                        "selling_price": 150.0,
                        "currency": "USD"
                    },
                    "inventory": {
                        "stock_quantity": 50,
                        "minimum_stock": 10
                    },
                    "created_at": "2024-01-15T09:00:00Z",
                    "updated_at": "2024-01-15T09:00:00Z"
                }
            ]
        }
        mod56_input = MOD56Input(**mod56_data)
        
        recommendations = {
            "recommendations": [
                {
                    "product_id": "test_001",
                    "recommended_platforms": ["Instagram", "TikTok"],
                    "target_audience": "Gen Z consumers",
                    "optimization_score": 0.85
                }
            ]
        }
        
        result = _format_mod80_output(mod56_input, recommendations, "job_123")
        
        assert result.batch_id == "job_123"
        assert len(result.optimized_products) == 1
        assert result.optimized_products[0].product_id == "test_001"
        assert result.optimized_products[0].optimization_score == 0.85
        assert "processed_at" in result.processing_metadata
        assert "total_products" in result.processing_metadata
    
    def test_format_mod80_output_missing_recommendations_key(self):
        """Test with missing recommendations key"""
        from worker.tasks import _format_mod80_output
        from MLOps_Pipeline.config.mod56_schema import MOD56Input
        
        mod56_data = {
            "mod56_batch": "batch_001",
            "timestamp": "2024-01-15T10:00:00Z",
            "products": []
        }
        mod56_input = MOD56Input(**mod56_data)
        
        with pytest.raises(ValueError, match="recommendations"):
            _format_mod80_output(mod56_input, {}, "job_123")
    
    def test_format_mod80_output_invalid_recommendations_type(self):
        """Test with invalid recommendations type"""
        from worker.tasks import _format_mod80_output
        from MLOps_Pipeline.config.mod56_schema import MOD56Input
        
        mod56_data = {
            "mod56_batch": "batch_001",
            "timestamp": "2024-01-15T10:00:00Z",
            "products": []
        }
        mod56_input = MOD56Input(**mod56_data)
        
        with pytest.raises(ValueError, match="must be a list"):
            _format_mod80_output(mod56_input, {"recommendations": "invalid"}, "job_123")
    
    def test_format_mod80_output_missing_required_field(self):
        """Test with missing required field in recommendation"""
        from worker.tasks import _format_mod80_output
        from MLOps_Pipeline.config.mod56_schema import MOD56Input
        
        mod56_data = {
            "mod56_batch": "batch_001",
            "timestamp": "2024-01-15T10:00:00Z",
            "products": []
        }
        mod56_input = MOD56Input(**mod56_data)
        
        recommendations = {
            "recommendations": [
                {
                    # Missing product_id, optimization_score, etc.
                    "target_audience": "Gen Z"
                }
            ]
        }
        
        with pytest.raises(ValueError, match="Invalid recommendation format"):
            _format_mod80_output(mod56_input, recommendations, "job_123")


class TestStoreResults:
    """Test cases for _store_results"""
    
    def test_store_results_logs_correctly(self, caplog):
        """Test that _store_results logs properly"""
        from worker.tasks import _store_results
        from MLOps_Pipeline.config.mod80_schema import MOD80Output
        
        mod80_output = MOD80Output(
            optimized_products=[],
            batch_id="job_123",
            processing_metadata={}
        )
        
        with caplog.at_level(logging.INFO):
            _store_results("job_123", mod80_output)
        
        assert "job_123" in caplog.text
        assert "database integration pending" in caplog.text


@pytest.mark.integration
class TestWorkerIntegration:
    """Integration tests requiring Celery worker"""
    
    def test_task_can_be_queued(self):
        """Test that task can be queued (requires running worker)"""
        # This is a placeholder for integration tests
        # In real CI/CD, you'd have a running worker
        pass
