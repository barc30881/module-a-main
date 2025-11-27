"""
Tests for new Celery worker tasks (Task #3)
Tests for process_products_batch, process_standard_to_mod80, 
process_standard_to_mod60, and validate_product_batch
"""
import pytest
from unittest.mock import patch, MagicMock, Mock
from datetime import datetime
from typing import Dict, Any

from worker.tasks import (
    process_products_batch,
    process_standard_to_mod80,
    process_standard_to_mod60,
    validate_product_batch
)
from MLOps_Pipeline.config.module_a_input_schema import (
    ModuleAStandardProduct,
    ModuleAInputBatch,
    InputSource,
    ProductCategory,
    ProductStatus,
    PriceType
)


@pytest.fixture
def sample_product_data():
    """Sample product data for testing"""
    return {
        "product_id": "PROD001",
        "title": "Test Product",
        "description": "Test product description for testing purposes",
        "category": ProductCategory.ELECTRONICS,
        "status": ProductStatus.ACTIVE,
        "price": 99.99,
        "currency": "USD",
        "brand": "TestBrand",
        "brand_id": "BRAND001"
    }


@pytest.fixture
def sample_batch_data(sample_product_data):
    """Sample batch data for testing"""
    product = ModuleAStandardProduct(**sample_product_data)
    batch = ModuleAInputBatch(
        batch_id="batch-test-001",
        source=InputSource.CSV,
        brand="TestBrand",
        products=[product]
    )
    return batch.model_dump()


@pytest.fixture
def mock_job():
    """Mock job object"""
    job = Mock()
    job.job_id = "test-job-123"
    job.celery_task_id = None
    job.mark_processing = Mock()
    job.mark_completed = Mock()
    job.mark_failed = Mock()
    return job


@pytest.fixture
def mock_session(mock_job):
    """Mock database session"""
    session = Mock()
    session.exec = Mock(return_value=Mock(first=Mock(return_value=mock_job)))
    session.commit = Mock()
    return session


class TestProcessProductsBatch:
    """Test cases for process_products_batch task"""
    
    @patch('worker.tasks.get_session')
    @patch('worker.tasks.OutputTransformer')
    def test_process_batch_success_both_outputs(
        self, 
        mock_transformer_class,
        mock_get_session,
        sample_batch_data,
        mock_session,
        mock_job
    ):
        """Test successful processing with both MOD80 and MOD60 outputs"""
        # Setup mocks
        mock_get_session.return_value.__enter__ = Mock(return_value=mock_session)
        mock_get_session.return_value.__exit__ = Mock(return_value=False)
        mock_get_session.return_value.__next__ = Mock(return_value=mock_session)
        
        mock_transformer = Mock()
        mock_transformer_class.return_value = mock_transformer
        
        # Mock MOD80 output
        mock_mod80 = Mock()
        mock_mod80.total_schedules = 1
        mock_mod80.model_dump = Mock(return_value={"total_schedules": 1, "schedules": []})
        mock_transformer.transform_to_mod80 = Mock(return_value=mock_mod80)
        
        # Mock MOD60 output
        mock_mod60 = Mock()
        mock_mod60.total_proposals = 1
        mock_mod60.model_dump = Mock(return_value={"total_proposals": 1, "proposals": []})
        mock_transformer.transform_to_mod60 = Mock(return_value=mock_mod60)
        
        # Execute
        result = process_products_batch(
            Mock(request=Mock(retries=0), max_retries=3),
            job_id="test-job-123",
            batch_data=sample_batch_data,
            output_types=['MOD80', 'MOD60']
        )
        
        # Assertions
        assert result['status'] == 'completed'
        assert result['job_id'] == 'test-job-123'
        assert result['processed_products'] == 1
        assert 'mod80' in result['outputs']
        assert 'mod60' in result['outputs']
        assert result['outputs']['mod80']['total_schedules'] == 1
        assert result['outputs']['mod60']['total_proposals'] == 1
        
        # Verify transformer was called
        mock_transformer.transform_to_mod80.assert_called_once()
        mock_transformer.transform_to_mod60.assert_called_once()
    
    @patch('worker.tasks.get_session')
    @patch('worker.tasks.OutputTransformer')
    def test_process_batch_mod80_only(
        self,
        mock_transformer_class,
        mock_get_session,
        sample_batch_data,
        mock_session,
        mock_job
    ):
        """Test processing with MOD80 output only"""
        # Setup mocks
        mock_get_session.return_value.__enter__ = Mock(return_value=mock_session)
        mock_get_session.return_value.__exit__ = Mock(return_value=False)
        mock_get_session.return_value.__next__ = Mock(return_value=mock_session)
        
        mock_transformer = Mock()
        mock_transformer_class.return_value = mock_transformer
        
        mock_mod80 = Mock()
        mock_mod80.total_schedules = 1
        mock_mod80.model_dump = Mock(return_value={"total_schedules": 1})
        mock_transformer.transform_to_mod80 = Mock(return_value=mock_mod80)
        
        # Execute
        result = process_products_batch(
            Mock(request=Mock(retries=0), max_retries=3),
            job_id="test-job-123",
            batch_data=sample_batch_data,
            output_types=['MOD80']
        )
        
        # Assertions
        assert result['status'] == 'completed'
        assert 'mod80' in result['outputs']
        assert 'mod60' not in result['outputs']
        mock_transformer.transform_to_mod80.assert_called_once()
        mock_transformer.transform_to_mod60.assert_not_called()
    
    @patch('worker.tasks.get_session')
    @patch('worker.tasks.OutputTransformer')
    def test_process_batch_mod60_only(
        self,
        mock_transformer_class,
        mock_get_session,
        sample_batch_data,
        mock_session,
        mock_job
    ):
        """Test processing with MOD60 output only"""
        # Setup mocks
        mock_get_session.return_value.__enter__ = Mock(return_value=mock_session)
        mock_get_session.return_value.__exit__ = Mock(return_value=False)
        mock_get_session.return_value.__next__ = Mock(return_value=mock_session)
        
        mock_transformer = Mock()
        mock_transformer_class.return_value = mock_transformer
        
        mock_mod60 = Mock()
        mock_mod60.total_proposals = 1
        mock_mod60.model_dump = Mock(return_value={"total_proposals": 1})
        mock_transformer.transform_to_mod60 = Mock(return_value=mock_mod60)
        
        # Execute
        result = process_products_batch(
            Mock(request=Mock(retries=0), max_retries=3),
            job_id="test-job-123",
            batch_data=sample_batch_data,
            output_types=['MOD60']
        )
        
        # Assertions
        assert result['status'] == 'completed'
        assert 'mod60' in result['outputs']
        assert 'mod80' not in result['outputs']
        mock_transformer.transform_to_mod60.assert_called_once()
        mock_transformer.transform_to_mod80.assert_not_called()
    
    @patch('worker.tasks.get_session')
    def test_process_batch_empty_products(
        self,
        mock_get_session,
        mock_session,
        mock_job
    ):
        """Test processing with empty products list"""
        # Setup mocks
        mock_get_session.return_value.__enter__ = Mock(return_value=mock_session)
        mock_get_session.return_value.__exit__ = Mock(return_value=False)
        mock_get_session.return_value.__next__ = Mock(return_value=mock_session)
        
        empty_batch = {
            "batch_id": "batch-test-001",
            "source": "CSV",
            "brand": "TestBrand",
            "products": [],
            "total_products": 0
        }
        
        # Execute
        result = process_products_batch(
            Mock(request=Mock(retries=0), max_retries=3),
            job_id="test-job-123",
            batch_data=empty_batch,
            output_types=['MOD80']
        )
        
        # Assertions
        assert result['status'] == 'failed'
        assert 'error' in result
        assert 'no products' in result['error'].lower()
    
    @patch('worker.tasks.get_session')
    @patch('worker.tasks.OutputTransformer')
    def test_process_batch_handles_exception(
        self,
        mock_transformer_class,
        mock_get_session,
        sample_batch_data,
        mock_session,
        mock_job
    ):
        """Test exception handling during processing"""
        # Setup mocks
        mock_get_session.return_value.__enter__ = Mock(return_value=mock_session)
        mock_get_session.return_value.__exit__ = Mock(return_value=False)
        mock_get_session.return_value.__next__ = Mock(return_value=mock_session)
        
        mock_transformer = Mock()
        mock_transformer_class.return_value = mock_transformer
        mock_transformer.transform_to_mod80.side_effect = Exception("Transform error")
        
        # Execute
        result = process_products_batch(
            Mock(request=Mock(retries=3), max_retries=3),
            job_id="test-job-123",
            batch_data=sample_batch_data,
            output_types=['MOD80']
        )
        
        # Assertions
        assert result['status'] == 'failed'
        assert 'error' in result
        assert result['error_type'] == 'Exception'
        mock_job.mark_failed.assert_called()


class TestProcessStandardToMod80:
    """Test cases for process_standard_to_mod80 task"""
    
    @patch('worker.tasks.process_products_batch')
    def test_calls_main_task_with_mod80_output(
        self,
        mock_process_batch,
        sample_batch_data
    ):
        """Test that it calls process_products_batch with MOD80 output type"""
        mock_self = Mock(request=Mock(retries=0), max_retries=3)
        mock_process_batch.return_value = {
            "status": "completed",
            "outputs": {"mod80": {"total_schedules": 1}}
        }
        
        # Execute
        result = process_standard_to_mod80(
            mock_self,
            job_id="test-job-123",
            batch_data=sample_batch_data
        )
        
        # Assertions
        mock_process_batch.assert_called_once_with(
            mock_self,
            job_id="test-job-123",
            batch_data=sample_batch_data,
            output_types=['MOD80']
        )
        assert result['status'] == 'completed'
        assert 'mod80' in result['outputs']


class TestProcessStandardToMod60:
    """Test cases for process_standard_to_mod60 task"""
    
    @patch('worker.tasks.process_products_batch')
    def test_calls_main_task_with_mod60_output(
        self,
        mock_process_batch,
        sample_batch_data
    ):
        """Test that it calls process_products_batch with MOD60 output type"""
        mock_self = Mock(request=Mock(retries=0), max_retries=3)
        mock_process_batch.return_value = {
            "status": "completed",
            "outputs": {"mod60": {"total_proposals": 1}}
        }
        
        # Execute
        result = process_standard_to_mod60(
            mock_self,
            job_id="test-job-123",
            batch_data=sample_batch_data
        )
        
        # Assertions
        mock_process_batch.assert_called_once_with(
            mock_self,
            job_id="test-job-123",
            batch_data=sample_batch_data,
            output_types=['MOD60']
        )
        assert result['status'] == 'completed'
        assert 'mod60' in result['outputs']


class TestValidateProductBatch:
    """Test cases for validate_product_batch task"""
    
    def test_validate_batch_all_valid(self, sample_batch_data):
        """Test validation with all valid products"""
        # Execute
        result = validate_product_batch(sample_batch_data)
        
        # Assertions
        assert result['status'] == 'validated'
        assert result['total_products'] == 1
        assert result['valid_products'] >= 0
        assert 'validation_results' in result
        assert len(result['validation_results']) == 1
    
    def test_validate_batch_with_invalid_product(self):
        """Test validation with invalid product"""
        invalid_product = {
            "product_id": "PROD001",
            "title": "AB",  # Too short (min 3 chars)
            "description": "Short",  # Too short (min 10 chars)
            "category": "electronics",
            "status": "active",
            "price": -10.0,  # Invalid negative price
            "currency": "USD",
            "brand": "TestBrand"
        }
        
        batch = ModuleAInputBatch(
            batch_id="batch-test-002",
            source=InputSource.CSV,
            brand="TestBrand",
            products=[ModuleAStandardProduct(**invalid_product)]
        )
        
        # Execute
        result = validate_product_batch(batch.model_dump())
        
        # Assertions
        assert result['status'] == 'validated'
        assert result['error_count'] > 0
    
    def test_validate_batch_handles_exception(self):
        """Test exception handling during validation"""
        invalid_batch = {
            "invalid": "data"
        }
        
        # Execute
        result = validate_product_batch(invalid_batch)
        
        # Assertions
        assert result['status'] == 'error'
        assert 'error' in result
        assert 'error_type' in result


class TestTaskIntegration:
    """Integration tests for task workflow"""
    
    @patch('worker.tasks.get_session')
    @patch('worker.tasks.OutputTransformer')
    def test_full_workflow_csv_to_outputs(
        self,
        mock_transformer_class,
        mock_get_session,
        sample_product_data,
        mock_session,
        mock_job
    ):
        """Test full workflow from CSV input to MOD80/MOD60 outputs"""
        # Setup mocks
        mock_get_session.return_value.__enter__ = Mock(return_value=mock_session)
        mock_get_session.return_value.__exit__ = Mock(return_value=False)
        mock_get_session.return_value.__next__ = Mock(return_value=mock_session)
        
        mock_transformer = Mock()
        mock_transformer_class.return_value = mock_transformer
        
        mock_mod80 = Mock()
        mock_mod80.total_schedules = 1
        mock_mod80.model_dump = Mock(return_value={"total_schedules": 1})
        mock_transformer.transform_to_mod80 = Mock(return_value=mock_mod80)
        
        mock_mod60 = Mock()
        mock_mod60.total_proposals = 1
        mock_mod60.model_dump = Mock(return_value={"total_proposals": 1})
        mock_transformer.transform_to_mod60 = Mock(return_value=mock_mod60)
        
        # Create batch
        product = ModuleAStandardProduct(**sample_product_data)
        batch = ModuleAInputBatch(
            batch_id="batch-integration-001",
            source=InputSource.CSV,
            brand="TestBrand",
            products=[product]
        )
        
        # Execute
        result = process_products_batch(
            Mock(request=Mock(retries=0), max_retries=3),
            job_id="integration-job-123",
            batch_data=batch.model_dump(),
            output_types=['MOD80', 'MOD60']
        )
        
        # Assertions
        assert result['status'] == 'completed'
        assert result['source'] == 'CSV'
        assert result['brand'] == 'TestBrand'
        assert result['processed_products'] == 1
        assert 'mod80' in result['outputs']
        assert 'mod60' in result['outputs']


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
