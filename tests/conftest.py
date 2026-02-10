"""
Test Configuration and Fixtures

This module contains pytest configuration and shared fixtures
for the Hospital Management System test suite.
"""

import pytest
import tempfile
import os
from datetime import datetime, date
from decimal import Decimal
from app import create_app, db
from app.models.user import User, Doctor, Patient, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import Transaction, Salary, PatientBilling, TransactionType, PaymentStatus, SalaryStatus
from app.models.medical import MedicalRecord, MedicalDocument


@pytest.fixture(scope='session')
def app():
    """Create application for testing."""
    # Create a temporary file for the test database
    db_fd, db_path = tempfile.mkstemp()
    
    app = create_app({
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}',
        'WTF_CSRF_ENABLED': False,
        'SECRET_KEY': 'test-secret-key'
    })
    
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()
    
    # Close file descriptor first
    os.close(db_fd)
    
    # Try to remove file, ignore errors on Windows
    try:
        os.unlink(db_path)
    except (OSError, PermissionError):
        # On Windows, the file might still be in use
        pass


@pytest.fixture
def client(app):
    """Create test client."""
    return app.test_client()


@pytest.fixture
def runner(app):
    """Create test CLI runner."""
    return app.test_cli_runner()


@pytest.fixture
def app_context(app):
    """Create application context for tests."""
    with app.app_context():
        yield app


@pytest.fixture
def db_session(app_context):
    """Create database session for tests."""
    yield db.session
    # Clean up after each test
    db.session.rollback()
    # Remove all data from tables
    for table in reversed(db.metadata.sorted_tables):
        db.session.execute(table.delete())
    db.session.commit()


# User fixtures
@pytest.fixture
def admin_user(db_session):
    """Create admin user for testing."""
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    user = User(
        username=f'admin_test_{unique_id}',
        email=f'admin_{unique_id}@test.com',
        role=UserRole.ADMIN,
        is_active=True
    )
    user.set_password('admin123')
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def doctor_user(db_session):
    """Create doctor user for testing."""
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    user = User(
        username=f'doctor_test_{unique_id}',
        email=f'doctor_{unique_id}@test.com',
        role=UserRole.DOCTOR,
        is_active=True
    )
    user.set_password('doctor123')
    db.session.add(user)
    db.session.commit()
    
    # Create doctor profile
    doctor = Doctor(
        id=user.id,
        specialization='Cardiology',
        license_number=f'DOC{unique_id}',
        phone='555-0123',
        consultation_fee=Decimal('150.00'),
        available_hours={
            'monday': {'available': True, 'start': '09:00', 'end': '17:00'},
            'tuesday': {'available': True, 'start': '09:00', 'end': '17:00'},
            'wednesday': {'available': True, 'start': '09:00', 'end': '17:00'},
            'thursday': {'available': True, 'start': '09:00', 'end': '17:00'},
            'friday': {'available': True, 'start': '09:00', 'end': '17:00'}
        }
    )
    db.session.add(doctor)
    db.session.commit()
    
    return user


@pytest.fixture
def patient_user(db_session):
    """Create patient user for testing."""
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    user = User(
        username=f'patient_test_{unique_id}',
        email=f'patient_{unique_id}@test.com',
        role=UserRole.PATIENT,
        is_active=True
    )
    user.set_password('patient123')
    db.session.add(user)
    db.session.commit()
    
    # Create patient profile
    patient = Patient(
        id=user.id,
        date_of_birth=date(1990, 5, 15),
        gender='Male',
        phone='555-0456',
        address='123 Test Street, Test City',
        emergency_contact='Jane Doe - 555-0789',
        medical_history='No known allergies'
    )
    db.session.add(patient)
    db.session.commit()
    
    return user


@pytest.fixture
def reception_user(db_session):
    """Create reception manager user for testing."""
    import uuid
    unique_id = str(uuid.uuid4())[:8]
    user = User(
        username=f'reception_test_{unique_id}',
        email=f'reception_{unique_id}@test.com',
        role=UserRole.RECEPTION_MANAGER,
        is_active=True
    )
    user.set_password('reception123')
    db.session.add(user)
    db.session.commit()
    return user


# Appointment fixtures
@pytest.fixture
def sample_appointment(db_session, doctor_user, patient_user, admin_user):
    """Create sample appointment for testing."""
    appointment = Appointment(
        patient_id=patient_user.id,
        doctor_id=doctor_user.id,
        appointment_date=datetime(2024, 6, 15, 10, 0),
        duration=30,
        status=AppointmentStatus.SCHEDULED,
        fee_amount=Decimal('150.00'),
        notes='Regular checkup',
        created_by=admin_user.id
    )
    db.session.add(appointment)
    db.session.commit()
    return appointment


# Financial fixtures
@pytest.fixture
def sample_transaction(db_session, admin_user):
    """Create sample transaction for testing."""
    transaction = Transaction(
        transaction_type=TransactionType.INCOME,
        category='Patient Payment',
        amount=Decimal('150.00'),
        description='Payment for consultation',
        processed_by=admin_user.id,
        transaction_date=datetime.utcnow()
    )
    db.session.add(transaction)
    db.session.commit()
    return transaction


@pytest.fixture
def sample_salary(db_session, doctor_user):
    """Create sample salary record for testing."""
    salary = Salary(
        employee_id=doctor_user.id,
        base_salary=Decimal('5000.00'),
        bonus=Decimal('500.00'),
        deductions=Decimal('200.00'),
        net_salary=Decimal('5300.00'),
        pay_period='2024-01',
        status=SalaryStatus.PAID,
        payment_date=datetime.utcnow()
    )
    db.session.add(salary)
    db.session.commit()
    return salary


@pytest.fixture
def sample_billing(db_session, patient_user, sample_appointment):
    """Create sample patient billing for testing."""
    billing = PatientBilling(
        patient_id=patient_user.id,
        appointment_id=sample_appointment.id,
        total_amount=Decimal('150.00'),
        paid_amount=Decimal('0.00'),
        outstanding_balance=Decimal('150.00'),
        payment_status=PaymentStatus.PENDING
    )
    db.session.add(billing)
    db.session.commit()
    return billing


# Medical record fixtures
@pytest.fixture
def sample_medical_record(db_session, patient_user, doctor_user, sample_appointment):
    """Create sample medical record for testing."""
    record = MedicalRecord(
        patient_id=patient_user.id,
        doctor_id=doctor_user.id,
        appointment_id=sample_appointment.id,
        diagnosis='Hypertension',
        treatment='Prescribed medication',
        prescription='Lisinopril 10mg daily',
        notes='Patient advised to monitor blood pressure',
        follow_up_required=True,
        follow_up_date=date(2024, 7, 15)
    )
    db.session.add(record)
    db.session.commit()
    return record


@pytest.fixture
def sample_medical_document(db_session, patient_user, admin_user):
    """Create sample medical document for testing."""
    document = MedicalDocument(
        patient_id=patient_user.id,
        document_type='Lab Report',
        file_path='/uploads/test_lab_report.pdf',
        original_filename='lab_report.pdf',
        file_size=1024,
        uploaded_by=admin_user.id
    )
    db.session.add(document)
    db.session.commit()
    return document


# Authentication fixtures
@pytest.fixture
def authenticated_client(client, admin_user, app_context):
    """Create authenticated client session."""
    with client:
        # Simulate login by setting session
        with client.session_transaction() as sess:
            sess['_user_id'] = str(admin_user.id)
            sess['_fresh'] = True
        yield client


@pytest.fixture
def doctor_authenticated_client(client, doctor_user, app_context):
    """Create doctor authenticated client session."""
    with client:
        with client.session_transaction() as sess:
            sess['_user_id'] = str(doctor_user.id)
            sess['_fresh'] = True
        yield client


@pytest.fixture
def patient_authenticated_client(client, patient_user, app_context):
    """Create patient authenticated client session."""
    with client:
        with client.session_transaction() as sess:
            sess['_user_id'] = str(patient_user.id)
            sess['_fresh'] = True
        yield client


@pytest.fixture
def reception_authenticated_client(client, reception_user, app_context):
    """Create reception authenticated client session."""
    with client:
        with client.session_transaction() as sess:
            sess['_user_id'] = str(reception_user.id)
            sess['_fresh'] = True
        yield client