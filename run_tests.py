#!/usr/bin/env python3
"""
Test Runner Script

This script provides a convenient way to run tests for the
Hospital Management System with various options and configurations.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path


def run_command(command, description=""):
    """Run a shell command and handle errors."""
    print(f"\n{'='*60}")
    if description:
        print(f"Running: {description}")
    print(f"Command: {' '.join(command)}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(command, check=True, capture_output=False)
        return result.returncode == 0
    except subprocess.CalledProcessError as e:
        print(f"Error: Command failed with exit code {e.returncode}")
        return False
    except FileNotFoundError:
        print(f"Error: Command not found: {command[0]}")
        return False


def install_dependencies():
    """Install test dependencies."""
    print("Installing test dependencies...")
    return run_command([
        sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
    ], "Installing dependencies")


def run_unit_tests():
    """Run unit tests only."""
    return run_command([
        sys.executable, "-m", "pytest", 
        "tests/test_models.py", 
        "tests/test_utils.py",
        "-v", "--tb=short"
    ], "Running unit tests")


def run_integration_tests():
    """Run integration tests only."""
    return run_command([
        sys.executable, "-m", "pytest", 
        "tests/test_routes.py", 
        "tests/test_auth.py",
        "-v", "--tb=short"
    ], "Running integration tests")


def run_all_tests():
    """Run all tests with coverage."""
    return run_command([
        sys.executable, "-m", "pytest", 
        "tests/",
        "-v", "--tb=short", 
        "--cov=app", 
        "--cov-report=html", 
        "--cov-report=term-missing"
    ], "Running all tests with coverage")


def run_specific_test(test_path):
    """Run a specific test file or test function."""
    return run_command([
        sys.executable, "-m", "pytest", 
        test_path,
        "-v", "--tb=short"
    ], f"Running specific test: {test_path}")


def run_tests_with_markers(markers):
    """Run tests with specific markers."""
    marker_args = []
    for marker in markers:
        marker_args.extend(["-m", marker])
    
    return run_command([
        sys.executable, "-m", "pytest", 
        "tests/",
        "-v", "--tb=short"
    ] + marker_args, f"Running tests with markers: {', '.join(markers)}")


def generate_coverage_report():
    """Generate detailed coverage report."""
    return run_command([
        sys.executable, "-m", "pytest", 
        "tests/",
        "--cov=app", 
        "--cov-report=html", 
        "--cov-report=xml",
        "--cov-report=term-missing",
        "--cov-fail-under=80"
    ], "Generating coverage report")


def lint_code():
    """Run code linting (if flake8 is available)."""
    try:
        return run_command([
            sys.executable, "-m", "flake8", 
            "app/", "tests/",
            "--max-line-length=120",
            "--exclude=migrations"
        ], "Running code linting")
    except:
        print("Flake8 not available, skipping linting")
        return True


def check_test_environment():
    """Check if test environment is properly set up."""
    print("Checking test environment...")
    
    # Check if pytest is available
    try:
        subprocess.run([sys.executable, "-m", "pytest", "--version"], 
                      check=True, capture_output=True)
        print("✓ pytest is available")
    except:
        print("✗ pytest is not available")
        return False
    
    # Check if test directory exists
    if Path("tests").exists():
        print("✓ tests directory exists")
    else:
        print("✗ tests directory not found")
        return False
    
    # Check if test files exist
    test_files = [
        "tests/conftest.py",
        "tests/test_models.py", 
        "tests/test_utils.py",
        "tests/test_routes.py",
        "tests/test_auth.py"
    ]
    
    for test_file in test_files:
        if Path(test_file).exists():
            print(f"✓ {test_file} exists")
        else:
            print(f"✗ {test_file} not found")
            return False
    
    print("Test environment is properly set up!")
    return True


def main():
    """Main function to handle command line arguments and run tests."""
    parser = argparse.ArgumentParser(
        description="Test runner for Hospital Management System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py --all                    # Run all tests
  python run_tests.py --unit                   # Run unit tests only
  python run_tests.py --integration            # Run integration tests only
  python run_tests.py --coverage               # Generate coverage report
  python run_tests.py --specific tests/test_models.py::TestUserModel::test_user_creation
  python run_tests.py --markers unit models    # Run tests with specific markers
  python run_tests.py --install                # Install dependencies
  python run_tests.py --check                  # Check test environment
        """
    )
    
    parser.add_argument("--all", action="store_true", 
                       help="Run all tests")
    parser.add_argument("--unit", action="store_true", 
                       help="Run unit tests only")
    parser.add_argument("--integration", action="store_true", 
                       help="Run integration tests only")
    parser.add_argument("--coverage", action="store_true", 
                       help="Generate coverage report")
    parser.add_argument("--specific", type=str, 
                       help="Run specific test file or function")
    parser.add_argument("--markers", nargs="+", 
                       help="Run tests with specific markers")
    parser.add_argument("--install", action="store_true", 
                       help="Install test dependencies")
    parser.add_argument("--check", action="store_true", 
                       help="Check test environment setup")
    parser.add_argument("--lint", action="store_true", 
                       help="Run code linting")
    
    args = parser.parse_args()
    
    # If no arguments provided, show help
    if len(sys.argv) == 1:
        parser.print_help()
        return
    
    success = True
    
    if args.install:
        success &= install_dependencies()
    
    if args.check:
        success &= check_test_environment()
    
    if args.lint:
        success &= lint_code()
    
    if args.unit:
        success &= run_unit_tests()
    
    if args.integration:
        success &= run_integration_tests()
    
    if args.all:
        success &= run_all_tests()
    
    if args.coverage:
        success &= generate_coverage_report()
    
    if args.specific:
        success &= run_specific_test(args.specific)
    
    if args.markers:
        success &= run_tests_with_markers(args.markers)
    
    if success:
        print("\n🎉 All operations completed successfully!")
        sys.exit(0)
    else:
        print("\n❌ Some operations failed!")
        sys.exit(1)


if __name__ == "__main__":
    main()