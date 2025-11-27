#!/usr/bin/env python3
"""
Manual test script for Task 3 verification
Tests the new Celery tasks without requiring a running worker
"""
import sys
from typing import Dict, Any

# Test imports
try:
    from worker.tasks import (
        process_products_batch,
        process_standard_to_mod80,
        process_standard_to_mod60,
        validate_product_batch
    )
    print("✅ Successfully imported all 4 new Celery tasks")
except ImportError as e:
    print(f"❌ Failed to import tasks: {e}")
    sys.exit(1)

# Test schema imports
try:
    from MLOps_Pipeline.config.module_a_input_schema import (
        ModuleAStandardProduct,
        ModuleAInputBatch,
        InputSource,
        ProductCategory,
        ProductStatus
    )
    print("✅ Successfully imported Module A schemas")
except ImportError as e:
    print(f"❌ Failed to import schemas: {e}")
    sys.exit(1)

# Test pipeline imports
try:
    from MLOps_Pipeline.config.transformation_pipeline import OutputTransformer
    from MLOps_Pipeline.config.data_validators import DataValidator
    print("✅ Successfully imported pipeline components")
except ImportError as e:
    print(f"❌ Failed to import pipeline: {e}")
    sys.exit(1)


def test_validation_task():
    """Test the validate_product_batch task"""
    print("\n" + "="*60)
    print("Testing: validate_product_batch")
    print("="*60)
    
    # Create test product
    from MLOps_Pipeline.config.module_a_input_schema import InputSource, ProductPricing
    product = ModuleAStandardProduct(
        product_id="TEST001",
        source=InputSource.MANUAL_CSV,
        title="Test Product for Validation",
        description="This is a test product with sufficient description length",
        category=ProductCategory.ELECTRONICS,
        brand="TestBrand",
        brand_id="BRAND001",
        pricing=ProductPricing(amount=99.99, currency="USD"),
        images=[],
        status=ProductStatus.AVAILABLE,
        contact={"email": "test@example.com"},
        location={"latitude": 0.0, "longitude": 0.0, "country": "Testland"}
    )
    
    # Create batch
    batch = ModuleAInputBatch(
        batch_id="batch-validation-test",
        source=InputSource.MANUAL_CSV,
        brand="TestBrand",
        products=[product],
        total_products=1
    )
    
    # Run validation
    try:
        # Pass product as dict to validator
        batch_dict = batch.model_dump()
        batch_dict['products'] = [product.model_dump()]
        result = validate_product_batch(batch_dict)
        print(f"✅ Validation completed")
        print(f"   Status: {result['status']}")
        print(f"   Total products: {result['total_products']}")
        print(f"   Valid products: {result['valid_products']}")
        print(f"   Errors: {result['error_count']}")
        print(f"   Warnings: {result['warning_count']}")
        return True
    except Exception as e:
        print(f"❌ Validation failed: {e}")
        return False


def test_output_transformer():
    """Test the OutputTransformer directly"""
    print("\n" + "="*60)
    print("Testing: OutputTransformer")
    print("="*60)
    
    # Create test product
    from MLOps_Pipeline.config.module_a_input_schema import InputSource, ProductPricing
    product = ModuleAStandardProduct(
        product_id="TEST002",
        source=InputSource.MANUAL_CSV,
        title="Test Product for Transformation",
        description="This product will be transformed to MOD80 and MOD60 formats",
        category=ProductCategory.ELECTRONICS,
        brand="TestBrand",
        brand_id="BRAND001",
        pricing=ProductPricing(amount=149.99, currency="USD"),
        images=[],
        status=ProductStatus.AVAILABLE,
        contact={"email": "test@example.com"},
        location={"latitude": 0.0, "longitude": 0.0, "country": "Testland"}
    )
    batch = ModuleAInputBatch(
        batch_id="batch-transform-test",
        source=InputSource.MANUAL_CSV,
        brand="TestBrand",
        products=[product],
        total_products=1
    )
    
    try:
        transformer = OutputTransformer()
        # Always pass dicts with brand_id
        # Test MOD80 transformation
        mod80_output = transformer.transform_to_mod80([product])
        print(f"✅ MOD80 transformation successful")
        print(f"   Total schedules: {mod80_output.total_schedules}")
        # Test MOD60 transformation
        mod60_output = transformer.transform_to_mod60([product])
        print(f"✅ MOD60 transformation successful")
        print(f"   Total proposals: {mod60_output.total_proposals}")
        return True
    except Exception as e:
        print(f"❌ Transformation failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_task_signatures():
    """Verify task signatures are correct"""
    print("\n" + "="*60)
    print("Testing: Task Signatures")
    print("="*60)
    
    # Check process_products_batch
    import inspect
    sig = inspect.signature(process_products_batch)
    params = list(sig.parameters.keys())
    expected = ['job_id', 'batch_data', 'output_types']
    if params == expected:
        print(f"✅ process_products_batch signature correct: {params}")
    else:
        print(f"❌ process_products_batch signature incorrect")
        print(f"   Expected: {expected}")
        print(f"   Got: {params}")
        return False
    
    # Check process_standard_to_mod80
    sig = inspect.signature(process_standard_to_mod80)
    params = list(sig.parameters.keys())
    expected = ['job_id', 'batch_data']
    if params == expected:
        print(f"✅ process_standard_to_mod80 signature correct: {params}")
    else:
        print(f"❌ process_standard_to_mod80 signature incorrect")
        print(f"   Expected: {expected}")
        print(f"   Got: {params}")
        return False
    
    # Check process_standard_to_mod60
    sig = inspect.signature(process_standard_to_mod60)
    params = list(sig.parameters.keys())
    expected = ['job_id', 'batch_data']
    if params == expected:
        print(f"✅ process_standard_to_mod60 signature correct: {params}")
    else:
        print(f"❌ process_standard_to_mod60 signature incorrect")
        print(f"   Expected: {expected}")
        print(f"   Got: {params}")
        return False
    
    # Check validate_product_batch
    sig = inspect.signature(validate_product_batch)
    params = list(sig.parameters.keys())
    expected = ['batch_data']
    if params == expected:
        print(f"✅ validate_product_batch signature correct: {params}")
    else:
        print(f"❌ validate_product_batch signature incorrect")
        return False
    
    return True


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("TASK 3 VERIFICATION - NEW CELERY TASKS")
    print("="*60)
    
    results = []
    
    # Test task signatures
    results.append(("Task Signatures", test_task_signatures()))
    
    # Test validation task
    results.append(("Validation Task", test_validation_task()))
    
    # Test output transformer
    results.append(("Output Transformer", test_output_transformer()))
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nResults: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All Task 3 verifications passed!")
        return 0
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
