# Pharma-Tamar Chatbot Testing System

A comprehensive testing framework designed to evaluate the fidelity, accuracy, and performance of the Pharma-Tamar Hebrew pharmaceutical chatbot system.

## 🎯 Testing Objectives

This testing system is designed to help you:

1. **Verify System Accuracy**: Ensure responses are factually correct and properly sourced
2. **Evaluate Response Quality**: Assess relevance, completeness, and Hebrew language quality
3. **Monitor Performance**: Track response times, throughput, and resource usage
4. **Validate Integration**: Ensure all system components work together correctly
5. **Maintain Reliability**: Catch regressions and ensure system stability

## 🏗️ Test Architecture

The testing system is organized into several specialized test suites:

### Core Test Suites

- **`test_api_endpoints.py`** - API functionality and response validation
- **`test_intent_classification.py`** - Intent detection accuracy and reliability
- **`test_rag_accuracy.py`** - RAG system retrieval and generation quality
- **`test_data_ingestion.py`** - Data crawling, processing, and storage
- **`test_integration.py`** - End-to-end system integration testing
- **`test_performance.py`** - Performance benchmarks and load testing
- **`test_accuracy_metrics.py`** - Response quality and accuracy evaluation

### Test Infrastructure

- **`conftest.py`** - Shared fixtures and test configuration
- **`run_tests.py`** - Test runner with various execution modes
- **`requirements-test.txt`** - Testing-specific dependencies

## 🚀 Quick Start

### 1. Install Testing Dependencies

```bash
# Install testing requirements
pip install -r tests/requirements-test.txt

# Or install specific packages
pip install pytest pytest-asyncio pytest-cov pytest-mock
```

### 2. Run Basic Tests

```bash
# Run all tests
python tests/run_tests.py

# Run specific test suite
python tests/run_tests.py --test-type basic

# Run with custom output file
python tests/run_tests.py --output my_test_report.json
```

### 3. Run Tests Directly with Pytest

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test file
python -m pytest tests/test_api_endpoints.py -v

# Run with coverage
python -m pytest tests/ --cov=app --cov-report=html
```

## 📊 Test Categories

### API Endpoint Testing
- **Health Checks**: Verify system status endpoints
- **Chat Functionality**: Test chat endpoint with various inputs
- **Error Handling**: Validate proper error responses
- **CORS Configuration**: Test cross-origin request handling
- **Request Validation**: Ensure proper input validation

### Intent Classification Testing
- **Pattern Recognition**: Test Hebrew text pattern matching
- **Intent Accuracy**: Verify correct intent classification
- **Edge Cases**: Handle boundary conditions and special characters
- **Consistency**: Ensure consistent classification across similar inputs

### RAG System Testing
- **Retrieval Quality**: Test source relevance and ranking
- **Generation Accuracy**: Validate response quality and grounding
- **Source Citation**: Ensure proper source attribution
- **Handoff Logic**: Test medical safety recommendations

### Data Ingestion Testing
- **Web Crawling**: Validate site coverage and content extraction
- **PDF Processing**: Test document text extraction
- **Vector Storage**: Verify embedding generation and storage
- **Data Quality**: Ensure content cleaning and validation

### Integration Testing
- **End-to-End Flow**: Test complete user interaction cycles
- **Component Communication**: Verify inter-service data flow
- **System Stability**: Test under various load conditions
- **Error Recovery**: Validate system resilience

### Performance Testing
- **Response Latency**: Measure response time benchmarks
- **Throughput**: Test system capacity under load
- **Resource Usage**: Monitor memory and CPU consumption
- **Scalability**: Test performance with varying data sizes

### Accuracy Metrics Testing
- **Response Quality**: Evaluate relevance and completeness
- **Source Validation**: Verify citation accuracy
- **Language Quality**: Assess Hebrew text quality
- **Medical Safety**: Validate safety guidelines enforcement

## 🔧 Test Configuration

### Environment Variables

The testing system uses mock data by default, but you can configure real testing:

```bash
# For integration testing with real services
export OPENAI_API_KEY="your-test-key"
export TEST_ENVIRONMENT="integration"
export TEST_DATA_DIR="/path/to/test/data"
```

### Test Data

Tests use realistic Hebrew pharmaceutical data:
- Product information queries
- Medical safety questions
- Order status inquiries
- General company information

### Mock Services

Most tests use mocked external services to ensure:
- **Fast Execution**: No external API calls
- **Predictable Results**: Consistent test outcomes
- **Isolated Testing**: No external dependencies
- **Cost Control**: No API usage charges

## 📈 Test Reports

### JSON Reports

The test runner generates comprehensive JSON reports:

```json
{
  "timestamp": "2024-01-15T10:30:00",
  "test_suite": "Pharma-Tamar Chatbot Testing System",
  "results": {
    "basic_tests": "...",
    "performance_tests": "...",
    "accuracy_tests": "..."
  },
  "summary": {
    "total_tests": 150,
    "passed": 145,
    "failed": 3,
    "skipped": 2,
    "errors": 0
  }
}
```

### Coverage Reports

Generate HTML coverage reports:

```bash
python -m pytest tests/ --cov=app --cov-report=html
# Open htmlcov/index.html in your browser
```

### Performance Reports

Performance tests include:
- Response time histograms
- Throughput measurements
- Resource usage graphs
- Load testing results

## 🎯 Testing Scenarios

### Hebrew Language Testing
- **RTL Text**: Right-to-left text rendering
- **Diacritics**: Hebrew vowel marks and accents
- **Mixed Language**: Hebrew-English combinations
- **Punctuation**: Hebrew-specific punctuation rules

### Medical Safety Testing
- **Dosage Queries**: Automatic handoff recommendations
- **Pregnancy Safety**: Medical disclaimer enforcement
- **Drug Interactions**: Safety guideline compliance
- **Side Effects**: Appropriate medical disclaimers

### Product Information Testing
- **Ingredient Lists**: Accurate component information
- **Usage Instructions**: Proper application guidance
- **Quality Standards**: Manufacturing quality claims
- **Company Information**: Accurate business details

## 🚨 Troubleshooting

### Common Issues

1. **Import Errors**: Ensure `tests/` directory is in Python path
2. **Mock Failures**: Check that external services are properly mocked
3. **Performance Failures**: Verify system resources are adequate
4. **Hebrew Text Issues**: Ensure proper UTF-8 encoding

### Debug Mode

Run tests with verbose output:

```bash
python tests/run_tests.py --verbose
python -m pytest tests/ -v -s
```

### Test Isolation

Run individual test classes or methods:

```bash
# Run specific test class
python -m pytest tests/test_api_endpoints.py::TestAPIEndpoints -v

# Run specific test method
python -m pytest tests/test_api_endpoints.py::TestAPIEndpoints::test_health_endpoint -v
```

## 🔄 Continuous Integration

### GitHub Actions

Example workflow for automated testing:

```yaml
name: Test Chatbot System
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install -r tests/requirements-test.txt
      - name: Run tests
        run: python tests/run_tests.py --test-type all
```

### Pre-commit Hooks

Install pre-commit hooks for automatic testing:

```bash
pip install pre-commit
pre-commit install
```

## 📚 Test Development

### Adding New Tests

1. **Create Test File**: Add new test file to `tests/` directory
2. **Follow Naming**: Use `test_*.py` naming convention
3. **Use Fixtures**: Leverage shared fixtures from `conftest.py`
4. **Mock External**: Mock external services for isolated testing
5. **Add Documentation**: Include clear test descriptions

### Test Best Practices

- **Descriptive Names**: Use clear, descriptive test method names
- **Single Responsibility**: Each test should verify one specific behavior
- **Proper Assertions**: Use specific assertions with clear error messages
- **Test Data**: Use realistic, representative test data
- **Cleanup**: Ensure proper cleanup after tests

### Mocking Guidelines

- **External APIs**: Mock OpenAI, external services
- **Database**: Mock ChromaDB operations
- **File System**: Use temporary files for testing
- **Network**: Mock HTTP requests and responses

## 🎉 Success Metrics

The testing system helps you achieve:

- **High Test Coverage**: >80% code coverage
- **Fast Execution**: Complete test suite runs in <5 minutes
- **Reliable Results**: Consistent test outcomes
- **Comprehensive Validation**: All system aspects tested
- **Performance Monitoring**: Continuous performance tracking

## 🤝 Contributing

### Reporting Issues

1. **Test Failures**: Include test output and error details
2. **Performance Issues**: Provide system specifications and load details
3. **Feature Requests**: Describe testing needs and use cases

### Improving Tests

1. **Coverage Gaps**: Identify untested functionality
2. **Performance Tests**: Add benchmarks for new features
3. **Edge Cases**: Discover and test boundary conditions
4. **Real-world Scenarios**: Add tests based on actual usage

## 📞 Support

For testing system support:

- **Documentation**: Review this README and test code
- **Issues**: Check existing GitHub issues
- **Community**: Engage with development team
- **Updates**: Keep testing dependencies current

---

**Remember**: A robust testing system is the foundation of a reliable, high-quality chatbot system. Regular testing helps maintain system integrity and user trust.
