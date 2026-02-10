# Design Document

## Overview

The Hospital Management System is designed as a modular Flask web application following the app factory pattern. The system implements a multi-tier architecture with clear separation of concerns, role-based access control, and comprehensive financial management capabilities. The application uses SQLAlchemy ORM for database operations, Flask-Login for authentication, and Bootstrap for responsive UI design.

## Architecture

### Application Structure
```
hospital_management/
├── app/
│   ├── __init__.py              # App factory
│   ├── models/                  # Database models
│   │   ├── __init__.py
│   │   ├── user.py             # User, Doctor, Patient models
│   │   ├── appointment.py      # Appointment model
│   │   ├── financial.py        # Financial transaction models
│   │   └── medical.py          # Medical records models
│   ├── auth/                   # Authentication blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── main/                   # Main application blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── admin/                  # Admin dashboard blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── doctor/                 # Doctor dashboard blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── patient/                # Patient dashboard blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── reception/              # Reception manager blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── financial/              # Financial management blueprint
│   │   ├── __init__.py
│   │   ├── routes.py
│   │   └── forms.py
│   ├── templates/              # Jinja2 templates
│   │   ├── base.html
│   │   ├── auth/
│   │   ├── admin/
│   │   ├── doctor/
│   │   ├── patient/
│   │   ├── reception/
│   │   └── financial/
│   ├── static/                 # Static files (CSS, JS, images)
│   │   ├── css/
│   │   ├── js/
│   │   └── img/
│   └── utils/                  # Utility functions
│       ├── __init__.py
│       ├── decorators.py       # Role-based access decorators
│       └── helpers.py          # Helper functions
├── migrations/                 # Database migrations
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
├── run.py                      # Application entry point
└── README.md                   # Documentation
```

### Technology Stack
- **Backend Framework**: Flask 2.3+
- **Database ORM**: SQLAlchemy with Flask-SQLAlchemy
- **Database**: SQLite (development), PostgreSQL (production ready)
- **Authentication**: Flask-Login with Werkzeug password hashing
- **Forms**: Flask-WTF with WTForms validation
- **Migration**: Flask-Migrate (Alembic)
- **Frontend**: Bootstrap 5.3+ with custom CSS
- **JavaScript**: Vanilla JS with Bootstrap components

## Components and Interfaces

### Authentication System
- **Flask-Login Integration**: Session-based authentication with remember me functionality
- **Password Security**: Werkzeug password hashing with salt
- **Role-Based Access Control**: Custom decorators for route protection
- **Session Management**: Secure session handling with configurable timeout

### User Management
- **User Model**: Base user class with polymorphic inheritance
- **Role System**: Enum-based role definition (Admin, Doctor, Patient, Reception Manager)
- **Profile Management**: Role-specific profile extensions
- **Account Status**: Active/inactive status with soft delete capability

### Appointment System
- **Scheduling Engine**: Time slot management with conflict detection
- **Multi-Role Booking**: Support for self-booking and proxy booking
- **Status Tracking**: Appointment lifecycle management (scheduled, completed, cancelled)
- **Notification System**: Email/SMS notifications for appointment updates

### Financial Management
- **Transaction Tracking**: Comprehensive financial transaction logging
- **Fee Management**: Dynamic fee calculation based on services
- **Salary Management**: Staff salary tracking with payment history
- **Expense Tracking**: Operational expense categorization and reporting
- **Revenue Analytics**: Earnings analysis with date-range filtering

### Medical Records
- **Patient History**: Comprehensive medical record management
- **Doctor Notes**: Timestamped medical observations and treatments
- **Document Storage**: File attachment support for medical documents
- **Privacy Controls**: HIPAA-compliant access controls

## Data Models

### User Hierarchy
```python
# Base User Model
class User:
    - id (Primary Key)
    - username (Unique)
    - email (Unique)
    - password_hash
    - role (Enum: Admin, Doctor, Patient, Reception)
    - is_active (Boolean)
    - created_at (DateTime)
    - updated_at (DateTime)

# Doctor Profile Extension
class Doctor:
    - id (Primary Key, Foreign Key to User)
    - specialization
    - license_number
    - phone
    - consultation_fee
    - available_hours (JSON)

# Patient Profile Extension  
class Patient:
    - id (Primary Key, Foreign Key to User)
    - date_of_birth
    - gender
    - phone
    - address
    - emergency_contact
    - medical_history (Text)
```

### Appointment Management
```python
class Appointment:
    - id (Primary Key)
    - patient_id (Foreign Key to Patient)
    - doctor_id (Foreign Key to Doctor)
    - appointment_date (DateTime)
    - duration (Integer, minutes)
    - status (Enum: Scheduled, Completed, Cancelled)
    - fee_amount (Decimal)
    - notes (Text)
    - created_by (Foreign Key to User)
    - created_at (DateTime)
    - updated_at (DateTime)
```

### Financial Models
```python
class Transaction:
    - id (Primary Key)
    - transaction_type (Enum: Income, Expense)
    - category (String)
    - amount (Decimal)
    - description (Text)
    - reference_id (Generic Foreign Key)
    - processed_by (Foreign Key to User)
    - transaction_date (DateTime)

class Salary:
    - id (Primary Key)
    - employee_id (Foreign Key to User)
    - base_salary (Decimal)
    - bonus (Decimal)
    - deductions (Decimal)
    - net_salary (Decimal)
    - pay_period (String)
    - payment_date (DateTime)
    - status (Enum: Pending, Paid)

class PatientBilling:
    - id (Primary Key)
    - patient_id (Foreign Key to Patient)
    - appointment_id (Foreign Key to Appointment)
    - total_amount (Decimal)
    - paid_amount (Decimal)
    - outstanding_balance (Decimal)
    - payment_status (Enum: Pending, Partial, Paid)
    - billing_date (DateTime)
```

### Medical Records
```python
class MedicalRecord:
    - id (Primary Key)
    - patient_id (Foreign Key to Patient)
    - doctor_id (Foreign Key to Doctor)
    - appointment_id (Foreign Key to Appointment)
    - diagnosis (Text)
    - treatment (Text)
    - prescription (Text)
    - notes (Text)
    - record_date (DateTime)

class MedicalDocument:
    - id (Primary Key)
    - patient_id (Foreign Key to Patient)
    - document_type (String)
    - file_path (String)
    - uploaded_by (Foreign Key to User)
    - upload_date (DateTime)
```

## Error Handling

### Exception Management
- **Custom Exception Classes**: Domain-specific exceptions for different error types
- **Global Error Handlers**: Flask error handlers for 404, 500, and custom exceptions
- **Logging Strategy**: Structured logging with different levels (DEBUG, INFO, WARNING, ERROR)
- **User-Friendly Messages**: Contextual error messages without exposing system details

### Validation Framework
- **Form Validation**: Server-side validation using WTForms validators
- **Model Validation**: SQLAlchemy model-level constraints and custom validators
- **Business Logic Validation**: Custom validation for appointment conflicts, financial constraints
- **Client-Side Validation**: JavaScript validation for immediate user feedback

### Data Integrity
- **Transaction Management**: Database transactions for complex operations
- **Constraint Enforcement**: Foreign key constraints and unique constraints
- **Audit Trail**: Change tracking for critical operations
- **Backup Strategy**: Automated database backup recommendations

## Testing Strategy

### Unit Testing
- **Model Testing**: SQLAlchemy model validation and relationship testing
- **Service Layer Testing**: Business logic testing with mocked dependencies
- **Form Testing**: WTForms validation testing
- **Utility Function Testing**: Helper function and decorator testing

### Integration Testing
- **API Endpoint Testing**: Flask test client for route testing
- **Database Integration**: Testing with test database instances
- **Authentication Flow Testing**: Login/logout and role-based access testing
- **Form Submission Testing**: End-to-end form processing testing

### Test Configuration
- **Test Database**: Separate SQLite database for testing
- **Test Data Fixtures**: Predefined test data for consistent testing
- **Mock Services**: Mocking external dependencies (email, SMS)
- **Coverage Reporting**: Code coverage analysis and reporting

### Performance Testing
- **Load Testing**: Simulated concurrent user testing
- **Database Query Optimization**: Query performance analysis
- **Response Time Monitoring**: API response time benchmarking
- **Memory Usage Analysis**: Application memory footprint testing

## Security Considerations

### Authentication Security
- **Password Policy**: Minimum complexity requirements
- **Session Security**: Secure session cookies with HTTPS
- **CSRF Protection**: Flask-WTF CSRF token implementation
- **Rate Limiting**: Login attempt rate limiting

### Authorization Framework
- **Role-Based Access**: Decorator-based route protection
- **Resource-Level Security**: User can only access their own data
- **Admin Privileges**: Elevated access controls for administrative functions
- **Audit Logging**: Security event logging and monitoring

### Data Protection
- **Input Sanitization**: XSS prevention through template escaping
- **SQL Injection Prevention**: SQLAlchemy ORM parameterized queries
- **File Upload Security**: Secure file handling and validation
- **Data Encryption**: Sensitive data encryption at rest

## Deployment Architecture

### Environment Configuration
- **Development**: SQLite database, debug mode enabled
- **Testing**: In-memory database, test-specific configurations
- **Production**: PostgreSQL database, optimized settings
- **Environment Variables**: Secure configuration management

### Scalability Design
- **Database Connection Pooling**: SQLAlchemy connection pool configuration
- **Caching Strategy**: Flask-Caching for frequently accessed data
- **Static File Serving**: CDN-ready static file organization
- **Load Balancer Ready**: Stateless session management

### Monitoring and Maintenance
- **Health Check Endpoints**: Application health monitoring
- **Performance Metrics**: Response time and resource usage tracking
- **Error Monitoring**: Centralized error tracking and alerting
- **Database Maintenance**: Migration strategy and backup procedures