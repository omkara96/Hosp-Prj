# Hospital Management System - Testing Framework

This directory contains the comprehensive testing framework for the Hospital Management System. The testing framework includes unit tests, integration tests, and test utilities to ensure code quality and reliability.

## Test Structure

```
tests/
├── __init__.py                 # Test package initialization
├── conftest.py                 # Pytest configuration and shared fixtures
├── test_models.py              # Unit tests for database models
├── test_utils.py               # Unit tests for utility functions
├── test_routes.py              # Integration tests for API routes
├── test_auth.py                # Authentication and authorization tests
├── test_factories.py           # Test data factories using factory_boy
└── README.md                   # This file
```

## Test Categories

### Unit Tests
- **Model Tests** (`test_models.py`): Test database models, relationships, and validation
- **Utility Tests** (`test_utils.py`): Test helper functions, decorators, and business logic

### Integration Tests
- **Route Tests** (`test_routes.py`): Test API endpoints, form submissions, and request handling
- **Authentication Tests** (`test_auth.py`): Test login/logout, session management, and access control

## Running Tests

### Prerequisites

Install test dependencies:
```bash
pip install -r requirements.txt
```

### Quick Start

Run all tests:
```bash
python run_tests.py --all
```

Run specific test categories:
```bash
# Unit tests only
python run_tests.py --unit

# Integration tests only
python run_tests.py --integration

# Generate coverage report
python run_tests.py --coverage
```

### Using pytest directly

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_models.py

# Run specific test class
pytest tests/test_models.py::TestUserModel

# Run specific test method
pytest tests/test_models.py::TestUserModel::test_user_creation

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run tests with markers
pytest tests/ -m "unit"
pytest tests/ -m "integration"
```

## Test Configuration

### pytest.ini
The `pytest.ini` file contains pytest configuration including:
- Test discovery patterns
- Coverage settings
- Test markers
- Warning filters

### conftest.py
Contains shared fixtures and test configuration:
- Application factory for testing
- Database setup and teardown
- User fixtures for different roles
- Authentication helpers

## Test Fixtures

### User Fixtures
- `admin_user`: Admin user with full permissions
- `doctor_user`: Doctor user with medical permissions
- `patient_user`: Patient user with limited permissions
- `reception_user`: Reception manager user

### Data Fixtures
- `sample_appointment`: Pre-created appointment for testing
- `sample_transaction`: Financial transaction for testing
- `sample_billing`: Patient billing record for testing
- `sample_medical_record`: Medical record for testing

### Authentication Fixtures
- `authenticated_client`: Client with admin authentication
- `doctor_authenticated_client`: Client with doctor authentication
- `patient_authenticated_client`: Client with patient authentication

## Test Factories

The `test_factories.py` file contains factory classes using factory_boy for creating test data:

```python
# Create test users
admin = AdminUserFactory()
doctor = DoctorUserFactory()
patient = PatientUserFactory()

# Create test appointments
appointment = AppointmentFactory()

# Create batch data
users = UserFactory.create_batch(10)
appointments = AppointmentFactory.create_batch(5)
```

## Test Markers

Tests are organized using pytest markers:

- `@pytest.mark.unit`: Unit tests
- `@pytest.mark.integration`: Integration tests
- `@pytest.mark.auth`: Authentication tests
- `@pytest.mark.models`: Model tests
- `@pytest.mark.routes`: Route tests
- `@pytest.mark.slow`: Slow-running tests

Run tests by marker:
```bash
pytest -m "unit"
pytest -m "integration"
pytest -m "not slow"
```

## Coverage Requirements

The testing framework enforces a minimum code coverage of 80%. Coverage reports are generated in:
- Terminal output (summary)
- HTML format (`htmlcov/index.html`)
- XML format (`coverage.xml`)

## Test Database

Tests use a separate SQLite database that is:
- Created fresh for each test session
- Isolated from the development database
- Automatically cleaned up after tests

## Writing New Tests

### Unit Test Example

```python
class TestNewFeature:
    """Test cases for new feature."""
    
    def test_feature_functionality(self, db_session):
        """Test basic functionality."""
        # Arrange
        user = User(username='test', email='test@example.com')
        db_session.add(user)
        db_session.commit()
        
        # Act
        result = some_function(user)
        
        # Assert
        assert result is not None
        assert result.status == 'success'
```

### Integration Test Example

```python
class TestNewRoute:
    """Test cases for new route."""
    
    def test_route_access(self, authenticated_client):
        """Test route access with authentication."""
        response = authenticated_client.get('/new/route')
        
        assert response.status_code == 200
        assert b'Expected Content' in response.data
    
    def test_route_post(self, authenticated_client, db_session):
        """Test POST request to route."""
        response = authenticated_client.post('/new/route', data={
            'field1': 'value1',
            'field2': 'value2'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        # Verify database changes
```

## Best Practices

1. **Test Isolation**: Each test should be independent and not rely on other tests
2. **Clear Naming**: Use descriptive test names that explain what is being tested
3. **Arrange-Act-Assert**: Structure tests with clear setup, execution, and verification
4. **Use Fixtures**: Leverage pytest fixtures for common test data and setup
5. **Mock External Dependencies**: Use mocking for external services and APIs
6. **Test Edge Cases**: Include tests for error conditions and boundary cases
7. **Keep Tests Fast**: Unit tests should run quickly; mark slow tests appropriately

## Continuous Integration

The testing framework is designed to work with CI/CD pipelines:

```yaml
# Example GitHub Actions workflow
- name: Run Tests
  run: |
    python run_tests.py --install
    python run_tests.py --all
    python run_tests.py --coverage
```

## Troubleshooting

### Common Issues

1. **Import Errors**: Ensure the application is properly installed and PYTHONPATH is set
2. **Database Errors**: Check that test database permissions are correct
3. **Fixture Errors**: Verify that all required fixtures are properly defined
4. **Coverage Issues**: Check that all code paths are covered by tests

### Debug Mode

Run tests with verbose output and debugging:
```bash
pytest tests/ -v -s --tb=long
```

### Test Data Cleanup

If tests are failing due to data conflicts:
```bash
# Clear test database
rm -f test_hospital.db

# Recreate test environment
python run_tests.py --check
```

## Contributing

When adding new features:
1. Write tests first (TDD approach)
2. Ensure all tests pass
3. Maintain or improve code coverage
4. Update test documentation as needed
5. Add appropriate test markers

## Resources

- [pytest documentation](https://docs.pytest.org/)
- [Flask testing documentation](https://flask.palletsprojects.com/en/2.3.x/testing/)
- [factory_boy documentation](https://factoryboy.readthedocs.io/)
- [Coverage.py documentation](https://coverage.readthedocs.io/)