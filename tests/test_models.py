"""
Model Unit Tests

This module contains unit tests for all database models
in the Hospital Management System.
"""

import pytest
from datetime import datetime, date, timedelta
from decimal import Decimal
from app.models.user import User, Doctor, Patient, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import Transaction, Salary, PatientBilling, TransactionType, PaymentStatus, SalaryStatus
from app.models.medical import MedicalRecord, MedicalDocument


class TestUserModel:
    """Test cases for User model."""
    
    def test_user_creation(self, db_session):
        """Test basic user creation."""
        user = User(
            username='testuser',
            email='test@example.com',
            role=UserRole.PATIENT
        )
        user.set_password('password123')
        
        db_session.add(user)
        db_session.commit()
        
        assert user.id is not None
        assert user.username == 'testuser'
        assert user.email == 'test@example.com'
        assert user.role == UserRole.PATIENT
        assert user.is_active is True
        assert user.created_at is not None
        assert user.updated_at is not None
    
    def test_password_hashing(self, db_session):
        """Test password hashing and verification."""
        user = User(username='testuser', email='test@example.com')
        password = 'securepassword123'
        
        user.set_password(password)
        
        assert user.password_hash is not None
        assert user.password_hash != password
        assert user.check_password(password) is True
        assert user.check_password('wrongpassword') is False
    
    def test_reset_token_generation(self, db_session):
        """Test password reset token generation and verification."""
        user = User(username='testuser', email='test@example.com')
        user.set_password('password123')  # Set password before saving
        db_session.add(user)
        db_session.commit()
        
        token = user.generate_reset_token()
        
        assert token is not None
        assert user.reset_token == token
        assert user.reset_token_expiry is not None
        assert user.verify_reset_token(token) is True
        assert user.verify_reset_token('invalid_token') is False
    
    def test_reset_token_expiry(self, db_session):
        """Test reset token expiry functionality."""
        user = User(username='testuser2', email='test2@example.com')
        user.set_password('password123')  # Set password before saving
        db_session.add(user)
        db_session.commit()
        
        token = user.generate_reset_token()
        
        # Manually set expiry to past
        user.reset_token_expiry = datetime.utcnow() - timedelta(hours=2)
        db_session.commit()
        
        assert user.verify_reset_token(token) is False
    
    def test_clear_reset_token(self, db_session):
        """Test clearing reset token."""
        user = User(username='testuser3', email='test3@example.com')
        user.set_password('password123')  # Set password before saving
        db_session.add(user)
        db_session.commit()
        
        user.generate_reset_token()
        assert user.reset_token is not None
        
        user.clear_reset_token()
        assert user.reset_token is None
        assert user.reset_token_expiry is None
    
    def test_user_repr(self, db_session):
        """Test user string representation."""
        user = User(username='testuser', email='test@example.com')
        assert str(user) == '<User testuser>'


class TestDoctorModel:
    """Test cases for Doctor model."""
    
    def test_doctor_creation(self, db_session, doctor_user):
        """Test doctor profile creation."""
        doctor = doctor_user.doctor_profile
        
        assert doctor is not None
        assert doctor.specialization == 'Cardiology'
        assert doctor.license_number.startswith('DOC')
        assert doctor.phone == '555-0123'
        assert doctor.consultation_fee == Decimal('150.00')
        assert doctor.available_hours is not None
    
    def test_doctor_user_relationship(self, db_session, doctor_user):
        """Test relationship between Doctor and User."""
        doctor = doctor_user.doctor_profile
        
        assert doctor.user == doctor_user
        assert doctor.user.username.startswith('doctor_test')
        assert doctor.user.role == UserRole.DOCTOR
    
    def test_doctor_repr(self, db_session, doctor_user):
        """Test doctor string representation."""
        doctor = doctor_user.doctor_profile
        expected_start = '<Doctor '
        expected_end = ' - Cardiology>'
        repr_str = str(doctor)
        assert repr_str.startswith(expected_start)
        assert repr_str.endswith(expected_end)
        assert 'doctor_test' in repr_str


class TestPatientModel:
    """Test cases for Patient model."""
    
    def test_patient_creation(self, db_session, patient_user):
        """Test patient profile creation."""
        patient = patient_user.patient_profile
        
        assert patient is not None
        assert patient.date_of_birth == date(1990, 5, 15)
        assert patient.gender == 'Male'
        assert patient.phone == '555-0456'
        assert patient.address == '123 Test Street, Test City'
        assert patient.emergency_contact == 'Jane Doe - 555-0789'
        assert patient.medical_history == 'No known allergies'
    
    def test_patient_user_relationship(self, db_session, patient_user):
        """Test relationship between Patient and User."""
        patient = patient_user.patient_profile
        
        assert patient.user == patient_user
        assert patient.user.username.startswith('patient_test')
        assert patient.user.role == UserRole.PATIENT
    
    def test_patient_repr(self, db_session, patient_user):
        """Test patient string representation."""
        patient = patient_user.patient_profile
        expected_start = '<Patient '
        expected_end = '>'
        repr_str = str(patient)
        assert repr_str.startswith(expected_start)
        assert repr_str.endswith(expected_end)
        assert 'patient_test' in repr_str


class TestAppointmentModel:
    """Test cases for Appointment model."""
    
    def test_appointment_creation(self, db_session, sample_appointment):
        """Test appointment creation."""
        appointment = sample_appointment
        
        assert appointment.id is not None
        assert appointment.appointment_date == datetime(2024, 6, 15, 10, 0)
        assert appointment.duration == 30
        assert appointment.status == AppointmentStatus.SCHEDULED
        assert appointment.fee_amount == Decimal('150.00')
        assert appointment.notes == 'Regular checkup'
        assert appointment.created_at is not None
        assert appointment.updated_at is not None
    
    def test_appointment_relationships(self, db_session, sample_appointment, doctor_user, patient_user):
        """Test appointment relationships."""
        appointment = sample_appointment
        
        assert appointment.patient.user == patient_user
        assert appointment.doctor.user == doctor_user
        assert appointment.created_by_user.username.startswith('admin_test')
    
    def test_appointment_repr(self, db_session, sample_appointment):
        """Test appointment string representation."""
        appointment = sample_appointment
        repr_str = str(appointment)
        assert repr_str.startswith('<Appointment 1: ')
        assert 'patient_test' in repr_str
        assert 'doctor_test' in repr_str
        assert ' with ' in repr_str


class TestTransactionModel:
    """Test cases for Transaction model."""
    
    def test_transaction_creation(self, db_session, sample_transaction):
        """Test transaction creation."""
        transaction = sample_transaction
        
        assert transaction.id is not None
        assert transaction.transaction_type == TransactionType.INCOME
        assert transaction.category == 'Patient Payment'
        assert transaction.amount == Decimal('150.00')
        assert transaction.description == 'Payment for consultation'
        assert transaction.transaction_date is not None
        assert transaction.created_at is not None
    
    def test_transaction_relationships(self, db_session, sample_transaction, admin_user):
        """Test transaction relationships."""
        transaction = sample_transaction
        
        assert transaction.processed_by_user == admin_user
    
    def test_transaction_repr(self, db_session, sample_transaction):
        """Test transaction string representation."""
        transaction = sample_transaction
        expected = '<Transaction 1: INCOME - 150.00>'
        assert str(transaction) == expected


class TestSalaryModel:
    """Test cases for Salary model."""
    
    def test_salary_creation(self, db_session, sample_salary):
        """Test salary creation."""
        salary = sample_salary
        
        assert salary.id is not None
        assert salary.base_salary == Decimal('5000.00')
        assert salary.bonus == Decimal('500.00')
        assert salary.deductions == Decimal('200.00')
        assert salary.net_salary == Decimal('5300.00')
        assert salary.pay_period == '2024-01'
        assert salary.status == SalaryStatus.PAID
        assert salary.payment_date is not None
        assert salary.created_at is not None
    
    def test_salary_relationships(self, db_session, sample_salary, doctor_user):
        """Test salary relationships."""
        salary = sample_salary
        
        assert salary.employee == doctor_user
    
    def test_salary_repr(self, db_session, sample_salary):
        """Test salary string representation."""
        salary = sample_salary
        repr_str = str(salary)
        assert repr_str.startswith('<Salary 1: ')
        assert 'doctor_test' in repr_str
        assert '2024-01' in repr_str


class TestPatientBillingModel:
    """Test cases for PatientBilling model."""
    
    def test_billing_creation(self, db_session, sample_billing):
        """Test patient billing creation."""
        billing = sample_billing
        
        assert billing.id is not None
        assert billing.total_amount == Decimal('150.00')
        assert billing.paid_amount == Decimal('0.00')
        assert billing.outstanding_balance == Decimal('150.00')
        assert billing.payment_status == PaymentStatus.PENDING
        assert billing.billing_date is not None
        assert billing.created_at is not None
        assert billing.updated_at is not None
    
    def test_billing_relationships(self, db_session, sample_billing, patient_user, sample_appointment):
        """Test billing relationships."""
        billing = sample_billing
        
        assert billing.patient.user == patient_user
        assert billing.appointment == sample_appointment
    
    def test_billing_repr(self, db_session, sample_billing):
        """Test billing string representation."""
        billing = sample_billing
        repr_str = str(billing)
        assert repr_str.startswith('<PatientBilling 1: ')
        assert 'patient_test' in repr_str
        assert '150.00' in repr_str


class TestMedicalRecordModel:
    """Test cases for MedicalRecord model."""
    
    def test_medical_record_creation(self, db_session, sample_medical_record):
        """Test medical record creation."""
        record = sample_medical_record
        
        assert record.id is not None
        assert record.diagnosis == 'Hypertension'
        assert record.treatment == 'Prescribed medication'
        assert record.prescription == 'Lisinopril 10mg daily'
        assert record.notes == 'Patient advised to monitor blood pressure'
        assert record.follow_up_required is True
        assert record.follow_up_date == date(2024, 7, 15)
        assert record.record_date is not None
        assert record.created_at is not None
        assert record.updated_at is not None
    
    def test_medical_record_relationships(self, db_session, sample_medical_record, patient_user, doctor_user, sample_appointment):
        """Test medical record relationships."""
        record = sample_medical_record
        
        assert record.patient.user == patient_user
        assert record.doctor.user == doctor_user
        assert record.appointment == sample_appointment
    
    def test_medical_record_repr(self, db_session, sample_medical_record):
        """Test medical record string representation."""
        record = sample_medical_record
        repr_str = str(record)
        assert repr_str.startswith('<MedicalRecord 1: ')
        assert 'patient_test' in repr_str


class TestMedicalDocumentModel:
    """Test cases for MedicalDocument model."""
    
    def test_medical_document_creation(self, db_session, sample_medical_document):
        """Test medical document creation."""
        document = sample_medical_document
        
        assert document.id is not None
        assert document.document_type == 'Lab Report'
        assert document.file_path == '/uploads/test_lab_report.pdf'
        assert document.original_filename == 'lab_report.pdf'
        assert document.file_size == 1024
        assert document.upload_date is not None
    
    def test_medical_document_relationships(self, db_session, sample_medical_document, patient_user, admin_user):
        """Test medical document relationships."""
        document = sample_medical_document
        
        assert document.patient.user == patient_user
        assert document.uploaded_by_user == admin_user
    
    def test_medical_document_repr(self, db_session, sample_medical_document):
        """Test medical document string representation."""
        document = sample_medical_document
        expected = '<MedicalDocument 1: lab_report.pdf>'
        assert str(document) == expected