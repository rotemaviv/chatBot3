@echo off
REM Pharma-Tamar Chatbot Testing System - Windows Batch Script
REM This script provides easy access to the testing system on Windows

echo.
echo ============================================================
echo   🧪 Pharma-Tamar Chatbot Testing System
echo ============================================================
echo.

:menu
echo Please select an option:
echo.
echo 1. Run all tests
echo 2. Run basic tests only
echo 3. Run performance tests
echo 4. Run accuracy tests
echo 5. Run integration tests
echo 6. Run tests with coverage
echo 7. Run tests in parallel
echo 8. Show test demo
echo 9. Install test dependencies
echo 0. Exit
echo.
set /p choice="Enter your choice (0-9): "

if "%choice%"=="1" goto run_all
if "%choice%"=="2" goto run_basic
if "%choice%"=="3" goto run_performance
if "%choice%"=="4" goto run_accuracy
if "%choice%"=="5" goto run_integration
if "%choice%"=="6" goto run_coverage
if "%choice%"=="7" goto run_parallel
if "%choice%"=="8" goto show_demo
if "%choice%"=="9" goto install_deps
if "%choice%"=="0" goto exit
echo Invalid choice. Please try again.
goto menu

:run_all
echo.
echo 🚀 Running all tests...
python tests/run_tests.py --test-type all
goto end

:run_basic
echo.
echo 🧪 Running basic tests...
python tests/run_tests.py --test-type basic
goto end

:run_performance
echo.
echo ⚡ Running performance tests...
python tests/run_tests.py --test-type performance
goto end

:run_accuracy
echo.
echo 🎯 Running accuracy tests...
python tests/run_tests.py --test-type accuracy
goto end

:run_integration
echo.
echo 🔗 Running integration tests...
python tests/run_tests.py --test-type integration
goto end

:run_coverage
echo.
echo 📊 Running tests with coverage...
python tests/run_tests.py --test-type coverage
goto end

:run_parallel
echo.
echo 🚀 Running tests in parallel...
python tests/run_tests.py --test-type parallel
goto end

:show_demo
echo.
echo 🎭 Running test demo...
python run_test_demo.py
goto end

:install_deps
echo.
echo 📦 Installing test dependencies...
pip install -r tests/requirements-test.txt
if %errorlevel% equ 0 (
    echo ✅ Dependencies installed successfully!
) else (
    echo ❌ Failed to install dependencies.
)
goto end

:end
echo.
echo ============================================================
echo Test execution completed.
echo ============================================================
echo.
pause
goto menu

:exit
echo.
echo 👋 Goodbye!
echo.
pause
exit /b 0
