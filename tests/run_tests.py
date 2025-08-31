#!/usr/bin/env python3
"""
Test runner script for Pharma-Tamar Chatbot testing system.
This script provides various testing configurations and generates comprehensive reports.
"""

import os
import sys
import subprocess
import argparse
import json
from datetime import datetime
from pathlib import Path

def run_command(command, description):
    """Run a command and handle errors gracefully."""
    print(f"\n🔄 {description}...")
    print(f"Command: {' '.join(command)}")
    
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True)
        print(f"✅ {description} completed successfully")
        return result.stdout
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed with exit code {e.returncode}")
        print(f"Error output: {e.stderr}")
        return None

def run_basic_tests():
    """Run basic test suite."""
    print("\n🧪 Running Basic Test Suite...")
    
    # Run tests with basic configuration
    command = [
        "python", "-m", "pytest", 
        "tests/",
        "-v",
        "--tb=short"
    ]
    
    return run_command(command, "Basic test suite")

def run_performance_tests():
    """Run performance tests."""
    print("\n⚡ Running Performance Tests...")
    
    command = [
        "python", "-m", "pytest",
        "tests/test_performance.py",
        "-v",
        "--tb=short",
        "--durations=10"
    ]
    
    return run_command(command, "Performance tests")

def run_accuracy_tests():
    """Run accuracy and quality tests."""
    print("\n🎯 Running Accuracy Tests...")
    
    command = [
        "python", "-m", "pytest",
        "tests/test_accuracy_metrics.py",
        "-v",
        "--tb=short"
    ]
    
    return run_command(command, "Accuracy tests")

def run_integration_tests():
    """Run integration tests."""
    print("\n🔗 Running Integration Tests...")
    
    command = [
        "python", "-m", "pytest",
        "tests/test_integration.py",
        "-v",
        "--tb=short"
    ]
    
    return run_command(command, "Integration tests")

def run_coverage_tests():
    """Run tests with coverage reporting."""
    print("\n📊 Running Tests with Coverage...")
    
    command = [
        "python", "-m", "pytest",
        "tests/",
        "--cov=app",
        "--cov-report=html",
        "--cov-report=term-missing",
        "--cov-fail-under=80"
    ]
    
    return run_command(command, "Coverage tests")

def run_parallel_tests():
    """Run tests in parallel for faster execution."""
    print("\n🚀 Running Tests in Parallel...")
    
    command = [
        "python", "-m", "pytest",
        "tests/",
        "-n", "auto",
        "--dist=loadfile"
    ]
    
    return run_command(command, "Parallel tests")

def generate_test_report(results, output_file="test_report.json"):
    """Generate a comprehensive test report."""
    report = {
        "timestamp": datetime.now().isoformat(),
        "test_suite": "Pharma-Tamar Chatbot Testing System",
        "results": results,
        "summary": {
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "errors": 0
        }
    }
    
    # Parse results to extract summary information
    for test_type, result in results.items():
        if result:
            # Basic parsing of pytest output to extract test counts
            lines = result.split('\n')
            for line in lines:
                if 'passed' in line and 'failed' in line:
                    # Extract numbers from lines like "5 passed, 1 failed in 2.34s"
                    parts = line.split()
                    for i, part in enumerate(parts):
                        if part.isdigit() and i > 0 and parts[i-1] in ['passed', 'failed', 'skipped', 'error']:
                            if parts[i-1] == 'passed':
                                report["summary"]["passed"] += int(part)
                            elif parts[i-1] == 'failed':
                                report["summary"]["failed"] += int(part)
                            elif parts[i-1] == 'skipped':
                                report["summary"]["skipped"] += int(part)
                            elif parts[i-1] == 'error':
                                report["summary"]["errors"] += int(part)
                            report["summary"]["total_tests"] += int(part)
    
    # Save report to file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 Test report saved to: {output_file}")
    return report

def print_summary(report):
    """Print a summary of test results."""
    print("\n" + "="*60)
    print("📋 TEST EXECUTION SUMMARY")
    print("="*60)
    
    summary = report["summary"]
    print(f"Total Tests: {summary['total_tests']}")
    print(f"✅ Passed: {summary['passed']}")
    print(f"❌ Failed: {summary['failed']}")
    print(f"⏭️  Skipped: {summary['skipped']}")
    print(f"🚨 Errors: {summary['errors']}")
    
    if summary['total_tests'] > 0:
        success_rate = (summary['passed'] / summary['total_tests']) * 100
        print(f"📈 Success Rate: {success_rate:.1f}%")
    
    print("="*60)

def main():
    """Main test runner function."""
    parser = argparse.ArgumentParser(description="Pharma-Tamar Chatbot Test Runner")
    parser.add_argument("--test-type", choices=["all", "basic", "performance", "accuracy", "integration", "coverage", "parallel"],
                       default="all", help="Type of tests to run")
    parser.add_argument("--output", default="test_report.json", help="Output file for test report")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    print("🧪 Pharma-Tamar Chatbot Testing System")
    print("=" * 50)
    print(f"Test Type: {args.test_type}")
    print(f"Output File: {args.output}")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 50)
    
    results = {}
    
    try:
        if args.test_type == "all" or args.test_type == "basic":
            results["basic_tests"] = run_basic_tests()
        
        if args.test_type == "all" or args.test_type == "performance":
            results["performance_tests"] = run_performance_tests()
        
        if args.test_type == "all" or args.test_type == "accuracy":
            results["accuracy_tests"] = run_accuracy_tests()
        
        if args.test_type == "all" or args.test_type == "integration":
            results["integration_tests"] = run_integration_tests()
        
        if args.test_type == "all" or args.test_type == "coverage":
            results["coverage_tests"] = run_coverage_tests()
        
        if args.test_type == "all" or args.test_type == "parallel":
            results["parallel_tests"] = run_parallel_tests()
        
        # Generate comprehensive report
        report = generate_test_report(results, args.output)
        
        # Print summary
        print_summary(report)
        
        # Exit with appropriate code
        if report["summary"]["failed"] > 0 or report["summary"]["errors"] > 0:
            print("\n❌ Some tests failed. Please review the results.")
            sys.exit(1)
        else:
            print("\n✅ All tests passed successfully!")
            sys.exit(0)
            
    except KeyboardInterrupt:
        print("\n\n⚠️  Test execution interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n💥 Unexpected error during test execution: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
