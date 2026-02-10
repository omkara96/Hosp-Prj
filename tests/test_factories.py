"""
Test Data Factories

This module contains factory classes for creating test data
using the factory_boy library for consistent test fixtures.
"""

import factory
from datetime import datetime, date, timedelta
from decimal import Decimal
from app import db
from app.models.user import User, Doctor, Patient, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import Transaction, Salary, PatientBilling, TransactionType, PaymentStatus, SalaryStatus
from app.models.medical import MedicalRecord, MedicalDocument


class UserFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating User instances."""
    
    class Meta:
        model = User
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    username = factory.Sequence(lambda n: f'user{n}')
    email = factory.LazyAttribute(lambda obj: f'{obj.username}@test.com')
    role = UserRole.PATIENT
    is_active = True
    created_at = factory.LazyFunction(datetime.utcnow)
    updated_at = factory.LazyFunction(datetime.utcnow)
    
    @factory.post_generation
    def set_password(obj, create, extracted, **kwargs):
        if not create:
            return
        password = extracted or 'password123'
        obj.set_password(password)


class AdminUserFactory(UserFactory):
    """Factory for creating Admin User instances."""
    
    username = factory.Sequence(lambda n: f'admin{n}')
    role = UserRole.ADMIN


class DoctorUserFactory(UserFactory):
    """Factory for creating Doctor User instances."""
    
    username = factory.Sequence(lambda n: f'doctor{n}')
    role = UserRole.DOCTOR


class PatientUserFactory(UserFactory):
    """Factory for creating Patient User instances."""
    
    username = factory.Sequence(lambda n: f'patient{n}')
    role = UserRole.PATIENT


class ReceptionUserFactory(UserFactory):
    """Factory for creating Reception Manager User instances."""
    
    username = factory.Sequence(lambda n: f'reception{n}')
    role = UserRole.RECEPTION_MANAGER


class DoctorFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating Doctor profile instances."""
    
    class Meta:
        model = Doctor
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    user = factory.SubFactory(DoctorUserFactory)
    id = factory.LazyAttribute(lambda obj: obj.user.id)
    specialization = factory.Faker('job')
    license_number = factory.Sequence(lambda n: f'DOC{n:06d}')
    phone = factory.Faker('phone_number')
    consultation_fee = factory.LazyFunction(lambda: Decimal('150.00'))
    available_hours = factory.LazyFunction(lambda: {
        'monday': {'available': True, 'start': '09:00', 'end': '17:00'},
        'tuesday': {'available': True, 'start': '09:00', 'end': '17:00'},
        'wednesday': {'available': True, 'start': '09:00', 'end': '17:00'},
        'thursday': {'available': True, 'start': '09:00', 'end': '17:00'},
        'friday': {'available': True, 'start': '09:00', 'end': '17:00'}
    })


class PatientFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating Patient profile instances."""
    
    class Meta:
        model = Patient
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    user = factory.SubFactory(PatientUserFactory)
    id = factory.LazyAttribute(lambda obj: obj.user.id)
    date_of_birth = factory.Faker('date_of_birth', minimum_age=18, maximum_age=80)
    gender = factory.Faker('random_element', elements=['Male', 'Female', 'Other'])
    phone = factory.Faker('phone_number')
    address = factory.Faker('address')
    emergency_contact = factory.Faker('name')
    medical_history = factory.Faker('text', max_nb_chars=200)


class AppointmentFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating Appointment instances."""
    
    class Meta:
        model = Appointment
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    patient = factory.SubFactory(PatientFactory)
    doctor = factory.SubFactory(DoctorFactory)
    patient_id = factory.LazyAttribute(lambda obj: obj.patient.id)
    doctor_id = factory.LazyAttribute(lambda obj: obj.doctor.id)
    appointment_date = factory.LazyFunction(
        lambda: datetime.utcnow() + timedelta(days=factory.Faker('random_int', min=1, max=30).generate())
    )
    duration = 30
    status = AppointmentStatus.SCHEDULED
    fee_amount = factory.LazyAttribute(lambda obj: obj.doctor.consultation_fee)
    notes = factory.Faker('text', max_nb_chars=100)
    created_by = factory.SubFactory(AdminUserFactory)
    created_at = factory.LazyFunction(datetime.utcnow)
    updated_at = factory.LazyFunction(datetime.utcnow)


class TransactionFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating Transaction instances."""
    
    class Meta:
        model = Transaction
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    transaction_type = TransactionType.INCOME
    category = factory.Faker('random_element', elements=[
        'Patient Payment', 'Insurance Payment', 'Consultation Fee'
    ])
    amount = factory.LazyFunction(lambda: Decimal(factory.Faker('random_int', min=50, max=500).generate()))
    description = factory.Faker('text', max_nb_chars=100)
    processed_by = factory.SubFactory(AdminUserFactory)
    transaction_date = factory.LazyFunction(datetime.utcnow)
    created_at = factory.LazyFunction(datetime.utcnow)


class ExpenseTransactionFactory(TransactionFactory):
    """Factory for creating Expense Transaction instances."""
    
    transaction_type = TransactionType.EXPENSE
    category = factory.Faker('random_element', elements=[
        'Office Supplies', 'Equipment', 'Utilities', 'Staff Salary'
    ])


class SalaryFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating Salary instances."""
    
    class Meta:
        model = Salary
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    employee = factory.SubFactory(DoctorUserFactory)
    employee_id = factory.LazyAttribute(lambda obj: obj.employee.id)
    base_salary = factory.LazyFunction(lambda: Decimal('5000.00'))
    bonus = factory.LazyFunction(lambda: Decimal('500.00'))
    deductions = factory.LazyFunction(lambda: Decimal('200.00'))
    net_salary = factory.LazyAttribute(
        lambda obj: obj.base_salary + obj.bonus - obj.deductions
    )
    pay_period = factory.LazyFunction(
        lambda: datetime.utcnow().strftime('%Y-%m')
    )
    payment_date = factory.LazyFunction(datetime.utcnow)
    status = SalaryStatus.PAID
    created_at = factory.LazyFunction(datetime.utcnow)


class PatientBillingFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating PatientBilling instances."""
    
    class Meta:
        model = PatientBilling
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    patient = factory.SubFactory(PatientFactory)
    appointment = factory.SubFactory(AppointmentFactory)
    patient_id = factory.LazyAttribute(lambda obj: obj.patient.id)
    appointment_id = factory.LazyAttribute(lambda obj: obj.appointment.id)
    total_amount = factory.LazyAttribute(lambda obj: obj.appointment.fee_amount)
    paid_amount = Decimal('0.00')
    outstanding_balance = factory.LazyAttribute(lambda obj: obj.total_amount)
    payment_status = PaymentStatus.PENDING
    billing_date = factory.LazyFunction(datetime.utcnow)
    due_date = factory.LazyFunction(
        lambda: datetime.utcnow() + timedelta(days=30)
    )
    created_at = factory.LazyFunction(datetime.utcnow)
    updated_at = factory.LazyFunction(datetime.utcnow)


class MedicalRecordFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating MedicalRecord instances."""
    
    class Meta:
        model = MedicalRecord
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    patient = factory.SubFactory(PatientFactory)
    doctor = factory.SubFactory(DoctorFactory)
    appointment = factory.SubFactory(AppointmentFactory)
    patient_id = factory.LazyAttribute(lambda obj: obj.patient.id)
    doctor_id = factory.LazyAttribute(lambda obj: obj.doctor.id)
    appointment_id = factory.LazyAttribute(lambda obj: obj.appointment.id)
    diagnosis = factory.Faker('text', max_nb_chars=200)
    treatment = factory.Faker('text', max_nb_chars=200)
    prescription = factory.Faker('text', max_nb_chars=100)
    notes = factory.Faker('text', max_nb_chars=300)
    follow_up_required = factory.Faker('boolean')
    follow_up_notes = factory.Faker('text', max_nb_chars=100)
    follow_up_date = factory.LazyFunction(
        lambda: date.today() + timedelta(days=factory.Faker('random_int', min=7, max=30).generate())
    )
    record_date = factory.LazyFunction(datetime.utcnow)
    created_at = factory.LazyFunction(datetime.utcnow)
    updated_at = factory.LazyFunction(datetime.utcnow)


class MedicalDocumentFactory(factory.alchemy.SQLAlchemyModelFactory):
    """Factory for creating MedicalDocument instances."""
    
    class Meta:
        model = MedicalDocument
        sqlalchemy_session = db.session
        sqlalchemy_session_persistence = 'commit'
    
    patient = factory.SubFactory(PatientFactory)
    uploaded_by = factory.SubFactory(AdminUserFactory)
    patient_id = factory.LazyAttribute(lambda obj: obj.patient.id)
    uploaded_by = factory.LazyAttribute(lambda obj: obj.uploaded_by.id)
    document_type = factory.Faker('random_element', elements=[
        'Lab Report', 'X-Ray', 'MRI Scan', 'Prescription', 'Insurance Form'
    ])
    file_path = factory.LazyAttribute(
        lambda obj: f'/uploads/{obj.document_type.lower().replace(" ", "_")}.pdf'
    )
    original_filename = factory.LazyAttribute(
        lambda obj: f'{obj.document_type.lower().replace(" ", "_")}.pdf'
    )
    file_size = factory.Faker('random_int', min=1024, max=1048576)  # 1KB to 1MB
    upload_date = factory.LazyFunction(datetime.utcnow)


# Utility functions for creating test data

def create_test_users(count=5):
    """Create multiple test users with different roles."""
    users = []
    users.append(AdminUserFactory())
    users.extend(DoctorUserFactory.create_batch(count // 4 or 1))
    users.extend(PatientUserFactory.create_batch(count // 2 or 2))
    users.extend(ReceptionUserFactory.create_batch(count // 4 or 1))
    return users


def create_test_appointments(count=10):
    """Create multiple test appointments."""
    return AppointmentFactory.create_batch(count)


def create_test_financial_data(count=20):
    """Create test financial data including transactions, salaries, and billing."""
    transactions = TransactionFactory.create_batch(count // 2)
    expenses = ExpenseTransactionFactory.create_batch(count // 4)
    salaries = SalaryFactory.create_batch(count // 8 or 1)
    billing = PatientBillingFactory.create_batch(count // 4)
    
    return {
        'transactions': transactions,
        'expenses': expenses,
        'salaries': salaries,
        'billing': billing
    }


def create_test_medical_records(count=15):
    """Create test medical records and documents."""
    records = MedicalRecordFactory.create_batch(count)
    documents = MedicalDocumentFactory.create_batch(count // 3 or 1)
    
    return {
        'records': records,
        'documents': documents
    }