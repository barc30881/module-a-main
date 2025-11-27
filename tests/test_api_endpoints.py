#!/usr/bin/env python3
"""
Quick verification test for Task 2: Products API Endpoints
Tests that all endpoints are properly defined and imports work
"""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all required imports work"""
    print("=" * 60)
    print("Task 2 Verification: Testing Imports")
    print("=" * 60)
    
    try:
        from app.api.products import router
        print("✓ Products router imported successfully")
        
        from app.api import products_router
        print("✓ Products router exported from app.api")
        
        from app.main import app
        print("✓ Main app imports products router")
        
        return True
    except Exception as e:
        print(f"✗ Import error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_router_structure():
    """Test router has all expected endpoints"""
    print("\n" + "=" * 60)
    print("Task 2 Verification: Testing Router Structure")
    print("=" * 60)
    
    try:
        from app.api.products import router
        
        print(f"\n✓ Router prefix: {router.prefix}")
        print(f"✓ Router tags: {router.tags}")
        print(f"✓ Total routes: {len(router.routes)}")
        
        # List all routes
        print("\nEndpoints defined:")
        for route in router.routes:
            if hasattr(route, 'path') and hasattr(route, 'methods'):
                methods = list(route.methods) if route.methods else ['GET']
                print(f"  {methods[0]:6s} {route.path}")
        
        # Expected endpoints
        expected_paths = [
            '/submit/csv',
            '/submit/xlsx',
            '/submit/json',
            '/submit/form',
            '/submit/api',
            '/batch'
        ]
        
        actual_paths = [route.path for route in router.routes if hasattr(route, 'path')]
        
        print("\n" + "-" * 60)
        print("Checking expected endpoints:")
        all_found = True
        for path in expected_paths:
            if path in actual_paths:
                print(f"  ✓ {path}")
            else:
                print(f"  ✗ {path} - MISSING")
                all_found = False
        
        return all_found
        
    except Exception as e:
        print(f"✗ Router structure error: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_dependencies():
    """Test that all dependencies are available"""
    print("\n" + "=" * 60)
    print("Task 2 Verification: Testing Dependencies")
    print("=" * 60)
    
    dependencies = [
        ('fastapi', 'FastAPI'),
        ('sqlmodel', 'SQLModel'),
        ('pydantic', 'Pydantic'),
    ]
    
    all_available = True
    for module, name in dependencies:
        try:
            __import__(module)
            print(f"✓ {name} ({module}) available")
        except ImportError:
            print(f"✗ {name} ({module}) NOT available")
            all_available = False
    
    # Test custom modules
    print("\nCustom modules:")
    try:
        from MLOps_Pipeline.config.module_a_input_schema import ModuleAStandardProduct
        print("✓ ModuleAStandardProduct schema available")
    except Exception as e:
        print(f"✗ ModuleAStandardProduct schema: {e}")
        all_available = False
    
    try:
        from MLOps_Pipeline.config.schema_converters import ConverterFactory
        print("✓ ConverterFactory available")
    except Exception as e:
        print(f"✗ ConverterFactory: {e}")
        all_available = False
    
    try:
        from MLOps_Pipeline.config.data_validators import DataValidator
        print("✓ DataValidator available")
    except Exception as e:
        print(f"✗ DataValidator: {e}")
        all_available = False
    
    return all_available


def test_endpoint_handlers():
    """Test that endpoint handlers are properly defined"""
    print("\n" + "=" * 60)
    print("Task 2 Verification: Testing Endpoint Handlers")
    print("=" * 60)
    
    try:
        from app.api import products
        
        handlers = [
            'submit_csv',
            'submit_xlsx',
            'submit_json',
            'submit_form',
            'submit_api_data',
            'submit_batch'
        ]
        
        all_found = True
        for handler in handlers:
            if hasattr(products, handler):
                func = getattr(products, handler)
                print(f"✓ {handler}() - {func.__doc__.split(chr(10))[0] if func.__doc__ else 'No docstring'}")
            else:
                print(f"✗ {handler}() - NOT FOUND")
                all_found = False
        
        return all_found
        
    except Exception as e:
        print(f"✗ Handler test error: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all verification tests"""
    print("\n" + "=" * 60)
    print("TASK 2: CREATE NEW API ENDPOINTS - VERIFICATION TEST")
    print("=" * 60)
    print()
    
    results = {
        'Imports': test_imports(),
        'Router Structure': test_router_structure(),
        'Dependencies': test_dependencies(),
        'Endpoint Handlers': test_endpoint_handlers()
    }
    
    # Summary
    print("\n" + "=" * 60)
    print("VERIFICATION SUMMARY")
    print("=" * 60)
    
    for test_name, passed in results.items():
        status = "✓ PASSED" if passed else "✗ FAILED"
        print(f"{test_name:25s}: {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "=" * 60)
    if all_passed:
        print("✓✓✓ ALL TESTS PASSED - TASK 2 COMPLETE ✓✓✓")
    else:
        print("✗✗✗ SOME TESTS FAILED - REVIEW ERRORS ABOVE ✗✗✗")
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == '__main__':
    exit(main())
