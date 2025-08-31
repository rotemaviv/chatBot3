#!/usr/bin/env python3
"""
Demo script for the Pharma-Tamar Chatbot Testing System.
This script demonstrates how to run tests and what they validate.
"""

import os
import sys
import subprocess
from pathlib import Path

def print_header(title):
    """Print a formatted header."""
    print("\n" + "="*60)
    print(f"🎯 {title}")
    print("="*60)

def print_section(title):
    """Print a formatted section header."""
    print(f"\n📋 {title}")
    print("-" * 40)

def check_environment():
    """Check if the testing environment is properly set up."""
    print_header("Environment Check")
    
    # Check Python version
    python_version = sys.version_info
    print(f"Python Version: {python_version.major}.{python_version.minor}.{python_version.micro}")
    
    # Check if tests directory exists
    tests_dir = Path("tests")
    if tests_dir.exists():
        print("✅ Tests directory found")
        
        # List test files
        test_files = list(tests_dir.glob("test_*.py"))
        print(f"Found {len(test_files)} test files:")
        for test_file in test_files:
            print(f"  - {test_file.name}")
    else:
        print("❌ Tests directory not found")
        return False
    
    # Check if requirements are installed
    try:
        import pytest
        print("✅ pytest is installed")
    except ImportError:
        print("❌ pytest is not installed")
        return False
    
    try:
        import psutil
        print("✅ psutil is installed")
    except ImportError:
        print("❌ psutil is not installed")
        return False
    
    return True

def run_simple_test():
    """Run a simple test to verify the system works."""
    print_section("Running Simple Test")
    
    try:
        # Run a simple test to check if the system works
        result = subprocess.run([
            "python", "-m", "pytest", 
            "tests/test_api_endpoints.py::TestAPIEndpoints::test_health_endpoint",
            "-v", "--tb=short"
        ], capture_output=True, text=True, timeout=30)
        
        if result.returncode == 0:
            print("✅ Simple test passed successfully!")
            return True
        else:
            print("❌ Simple test failed")
            print(f"Error output: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print("❌ Test timed out")
        return False
    except Exception as e:
        print(f"❌ Error running test: {e}")
        return False

def show_test_capabilities():
    """Show what the testing system can test."""
    print_section("Testing System Capabilities")
    
    capabilities = {
        "API Endpoints": [
            "Health check endpoints",
            "Chat functionality",
            "Configuration endpoints",
            "Error handling",
            "CORS configuration"
        ],
        "Intent Classification": [
            "Hebrew text pattern matching",
            "Medical query detection",
            "Product information queries",
            "Order status queries",
            "Smalltalk detection"
        ],
        "RAG System": [
            "Retrieval accuracy",
            "Source relevance scoring",
            "Response generation quality",
            "Source citation accuracy",
            "Medical safety handoffs"
        ],
        "Data Ingestion": [
            "Web crawling coverage",
            "PDF text extraction",
            "Content chunking",
            "Vector database operations",
            "Data quality validation"
        ],
        "Integration": [
            "End-to-end workflows",
            "Component communication",
            "System stability",
            "Error recovery",
            "Load handling"
        ],
        "Performance": [
            "Response latency",
            "Throughput under load",
            "Resource usage monitoring",
            "Scalability testing",
            "Concurrent request handling"
        ],
        "Accuracy Metrics": [
            "Response quality scoring",
            "Source validation",
            "Hebrew language quality",
            "Medical safety compliance",
            "Information accuracy"
        ]
    }
    
    for category, features in capabilities.items():
        print(f"\n🔹 {category}:")
        for feature in features:
            print(f"  • {feature}")

def show_usage_examples():
    """Show examples of how to use the testing system."""
    print_section("Usage Examples")
    
    examples = [
        ("Run all tests", "python tests/run_tests.py"),
        ("Run specific test suite", "python tests/run_tests.py --test-type performance"),
        ("Run with coverage", "python -m pytest tests/ --cov=app --cov-report=html"),
        ("Run tests in parallel", "python tests/run_tests.py --test-type parallel"),
        ("Run individual test file", "python -m pytest tests/test_api_endpoints.py -v"),
        ("Run specific test method", "python -m pytest tests/test_api_endpoints.py::TestAPIEndpoints::test_health_endpoint -v"),
        ("Generate test report", "python tests/run_tests.py --output my_report.json")
    ]
    
    for description, command in examples:
        print(f"\n📝 {description}:")
        print(f"   {command}")

def show_test_data_examples():
    """Show examples of test data used."""
    print_section("Test Data Examples")
    
    print("\n🔹 Hebrew Queries Tested:")
    hebrew_queries = [
        "מה זה תערובת אנרג'י?",
        "איך להשתמש במוצר?",
        "מה המינון המומלץ?",
        "האם זה בטוח בהריון?",
        "מה הסטטוס של ההזמנה שלי?",
        "שלום, מה נשמע?"
    ]
    
    for query in hebrew_queries:
        print(f"  • {query}")
    
    print("\n🔹 Response Quality Metrics:")
    metrics = [
        "Relevance Score (0-1)",
        "Completeness Score (0-1)",
        "Accuracy Score (0-1)",
        "Overall Quality Score (0-1)",
        "Source Citation Count",
        "Handoff Recommendation"
    ]
    
    for metric in metrics:
        print(f"  • {metric}")

def main():
    """Main demo function."""
    print_header("Pharma-Tamar Chatbot Testing System Demo")
    
    print("This demo will show you how the testing system works and what it can test.")
    
    # Check environment
    if not check_environment():
        print("\n❌ Environment check failed. Please install required dependencies.")
        print("Run: pip install -r tests/requirements-test.txt")
        return
    
    # Run simple test
    if not run_simple_test():
        print("\n❌ Simple test failed. Please check the system setup.")
        return
    
    # Show capabilities
    show_test_capabilities()
    
    # Show usage examples
    show_usage_examples()
    
    # Show test data examples
    show_test_data_examples()
    
    print_header("Demo Complete")
    print("🎉 The testing system is ready to use!")
    print("\nNext steps:")
    print("1. Run: python tests/run_tests.py --test-type all")
    print("2. Check the generated test report")
    print("3. Review the test coverage")
    print("4. Customize tests for your specific needs")
    
    print("\nFor more information, see: tests/README.md")

if __name__ == "__main__":
    main()
