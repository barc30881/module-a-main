#!/usr/bin/env python3
"""
API Endpoint Verification for Task 3
Verifies all 6 endpoints are properly integrated with Celery tasks
"""
import sys
import re

def check_endpoint_integration(file_path: str) -> dict:
    """Check that all endpoints call process_products_batch"""
    
    with open(file_path, 'r') as f:
        content = f.read()
    
    results = {
        "endpoints_found": [],
        "celery_calls_found": [],
        "todos_found": [],
        "all_integrated": False
    }
    
    # Find all POST endpoints for submission
    endpoint_pattern = r'@router\.post\("(/submit/\w+|/batch)"'
    endpoints = re.findall(endpoint_pattern, content)
    results["endpoints_found"] = endpoints
    
    # Find all process_products_batch.delay calls
    celery_pattern = r'celery_task = process_products_batch\.delay\('
    celery_calls = re.findall(celery_pattern, content)
    results["celery_calls_found"] = celery_calls
    
    # Find any remaining TODOs
    todo_pattern = r'# TODO.*Task #3'
    todos = re.findall(todo_pattern, content, re.IGNORECASE)
    results["todos_found"] = todos
    
    # Check if all endpoints are integrated
    expected_endpoints = 6
    expected_calls = 6  # At least 6 (could be more if JSON has multiple branches)
    
    results["all_integrated"] = (
        len(endpoints) >= expected_endpoints and
        len(celery_calls) >= expected_calls and
        len(todos) == 0
    )
    
    return results


def check_task_file(file_path: str) -> dict:
    """Check worker/tasks.py has all required tasks"""
    
    with open(file_path, 'r') as f:
        content = f.read()
    
    results = {
        "tasks_found": [],
        "imports_found": [],
        "all_tasks_present": False
    }
    
    # Required tasks
    required_tasks = [
        "def process_products_batch",
        "def process_standard_to_mod80",
        "def process_standard_to_mod60",
        "def validate_product_batch"
    ]
    
    for task in required_tasks:
        if task in content:
            results["tasks_found"].append(task.replace("def ", ""))
    
    # Required imports
    required_imports = [
        "from MLOps_Pipeline.config.module_a_input_schema import",
        "from MLOps_Pipeline.config.transformation_pipeline import",
        "from MLOps_Pipeline.config.schema_converters import",
        "from MLOps_Pipeline.config.data_validators import"
    ]
    
    for imp in required_imports:
        if imp in content:
            results["imports_found"].append(imp.split("import")[0].strip())
    
    results["all_tasks_present"] = len(results["tasks_found"]) == len(required_tasks)
    
    return results


def main():
    """Run verification checks"""
    print("="*70)
    print("TASK 3 - API INTEGRATION VERIFICATION")
    print("="*70)
    
    # Check worker/tasks.py
    print("\n📋 Checking worker/tasks.py...")
    print("-" * 70)
    
    try:
        task_results = check_task_file("/workspaces/module-a/worker/tasks.py")
        
        print(f"✅ Tasks found: {len(task_results['tasks_found'])}/4")
        for task in task_results['tasks_found']:
            print(f"   ✓ {task}")
        
        print(f"\n✅ Imports found: {len(task_results['imports_found'])}/4")
        for imp in task_results['imports_found']:
            print(f"   ✓ {imp}")
        
        if task_results['all_tasks_present']:
            print("\n✅ All required tasks present in worker/tasks.py")
        else:
            print("\n❌ Missing tasks in worker/tasks.py")
    except Exception as e:
        print(f"❌ Error checking worker/tasks.py: {e}")
        return 1
    
    # Check app/api/products.py
    print("\n📋 Checking app/api/products.py...")
    print("-" * 70)
    
    try:
        api_results = check_endpoint_integration("/workspaces/module-a/app/api/products.py")
        
        print(f"✅ Endpoints found: {len(api_results['endpoints_found'])}")
        for endpoint in api_results['endpoints_found']:
            print(f"   ✓ {endpoint}")
        
        print(f"\n✅ Celery task calls found: {len(api_results['celery_calls_found'])}")
        
        print(f"\n✅ TODO comments found: {len(api_results['todos_found'])}")
        if api_results['todos_found']:
            for todo in api_results['todos_found']:
                print(f"   ⚠️  {todo}")
        else:
            print("   ✓ No TODO comments (all integrated)")
        
        if api_results['all_integrated']:
            print("\n✅ All endpoints properly integrated with Celery")
        else:
            print("\n❌ Endpoints not fully integrated")
    except Exception as e:
        print(f"❌ Error checking app/api/products.py: {e}")
        return 1
    
    # Final summary
    print("\n" + "="*70)
    print("VERIFICATION SUMMARY")
    print("="*70)
    
    all_passed = (
        task_results['all_tasks_present'] and 
        api_results['all_integrated']
    )
    
    if all_passed:
        print("✅ TASK 3 COMPLETE - All requirements met!")
        print("\n📊 Statistics:")
        print(f"   • 4/4 Celery tasks implemented")
        print(f"   • {len(api_results['endpoints_found'])}/6 API endpoints found")
        print(f"   • {len(api_results['celery_calls_found'])} Celery task calls")
        print(f"   • 0 TODO comments remaining")
        print("\n🎉 Ready for integration testing!")
        return 0
    else:
        print("❌ TASK 3 INCOMPLETE - Some requirements not met")
        return 1


if __name__ == "__main__":
    sys.exit(main())
