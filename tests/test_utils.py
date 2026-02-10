"""
Utility Functions Unit Tests

This module contains unit tests for utility functions and services
in the Hospital Management System.
"""

import pytest
from datetime import datetime, date, timedelta
from decimal import Decimal
from unittest.mock import Mock, patch
from flask_login import AnonymousUserMixin
from app.utils.helpers import (
    nl2br, calculate_age, format_currency, generate_appointment_slots,
    calculate_outstanding_balance, is_admin, is_doctor, is_patient,
    is_reception_manager, is_staff, can_manage_users, can_manage_appointments,
    can_view_financial_data, can_manage_medical_records, can_access_patient_data,
    can_access_appointment, can_book_appointment_for_patient, get_accessible_user_roles,
    can_edit_medical_record, can_view_medical_record, has_treated_patient
)
from app.utils.decorators import role_required, roles_required, resource_owner_required
from app.appointment.utils import (
    check_appointment_conflict, get_doctor_availability, calculate_appointment_fee,
    get_upcoming_appointments, get_appointment_history
)
from app.financial.utils import (
    calculate_appointment_fee as financial_calculate_fee, create_patient_bill,
    process_payment, get_patient_outstanding_balance, get_overdue_bills,
    generate_receipt_data, process_salary_payment, record_expense,
    get_expense_summary, get_salary_summary
)
from app.models.user import User, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import PaymentStatus, TransactionType
from app.models.medical import MedicalRecord


class TestHelperFunctions:
    """Test cases for helper functions."""
    
    def test_nl2br(self):
        """Test newline to HTML break conversion."""
        assert nl2br("Line 1\nLine 2") == "Line 1<br>Line 2"
        assert nl2br("Line 1\nLine 2\nLine 3") == "Line 1<br>Line 2<br>Line 3"
        assert nl2br("No newlines") == "No newlines"
        assert nl2br("") == ""
        assert nl2br(None) == ""
        # Test handling of existing <br> tags
        assert nl2br("Line 1<br>Line 2") == "Line 1<br>Line 2"
        assert nl2br("Line 1<br/>\nLine 2") == "Line 1<br>Line 2"
        assert nl2br("Line 1<BR>Line 2") == "Line 1<br>Line 2"
    
    def test_calculate_age(self):
        """Test age calculation from birth date."""
        # Test with a known date
        birth_date = date(1990, 5, 15)
        with patch('app.utils.helpers.datetime') as mock_datetime:
            mock_datetime.now.return_value.date.return_value = date(2024, 6, 15)
            age = calculate_age(birth_date)
            assert age == 34
        
        # Test with birthday not yet occurred this year
        birth_date = date(1990, 12, 15)
        with patch('app.utils.helpers.datetime') as mock_datetime:
            mock_datetime.now.return_value.date.return_value = date(2024, 6, 15)
            age = calculate_age(birth_date)
            assert age == 33
        
        # Test with None
        assert calculate_age(None) is None
    
    def test_format_currency(self):
        """Test currency formatting."""
        assert format_currency(Decimal('100.50')) == "$100.50"
        assert format_currency(Decimal('0.00')) == "$0.00"
        assert format_currency(Decimal('1234.56')) == "$1234.56"
        assert format_currency(None) == "$0.00"
    
    def test_generate_appointment_slots(self):
        """Test appointment slot generation."""
        start_time = datetime(2024, 6, 15, 9, 0)
        end_time = datetime(2024, 6, 15, 11, 0)
        
        slots = generate_appointment_slots(start_time, end_time, 30)
        
        assert len(slots) == 4  # 9:00, 9:30, 10:00, 10:30
        assert slots[0] == start_time
        assert slots[1] == datetime(2024, 6, 15, 9, 30)
        assert slots[2] == datetime(2024, 6, 15, 10, 0)
        assert slots[3] == datetime(2024, 6, 15, 10, 30)
    
    def test_calculate_outstanding_balance(self):
        """Test outstanding balance calculation."""
        assert calculate_outstanding_balance(Decimal('100.00'), Decimal('30.00')) == Decimal('70.00')
        assert calculate_outstanding_balance(Decimal('100.00'), Decimal('100.00')) == Decimal('0.00')
        assert calculate_outstanding_balance(Decimal('100.00'), Decimal('150.00')) == Decimal('0.00')
        assert calculate_outstanding_balance(None, Decimal('30.00')) == Decimal('0.00')
        assert calculate_outstanding_balance(Decimal('100.00'), None) == Decimal('100.00')


class TestPermissionHelpers:
    """Test cases for permission helper functions."""
    
    @patch('app.utils.helpers.current_user')
    def test_is_admin(self, mock_current_user):
        """Test admin role checking."""
        # Test authenticated admin
        mock_current_user.is_authenticated = True
        mock_current_user.role = UserRole.ADMIN
        assert is_admin() is True
        
        # Test authenticated non-admin
        mock_current_user.role = UserRole.DOCTOR
        assert is_admin() is False
        
        # Test unauthenticated user
        mock_current_user.is_authenticated = False
        assert is_admin() is False
    
    @patch('app.utils.helpers.current_user')
    def test_is_doctor(self, mock_current_user):
        """Test doctor role checking."""
        mock_current_user.is_authenticated = True
        mock_current_user.role = UserRole.DOCTOR
        assert is_doctor() is True
        
        mock_current_user.role = UserRole.PATIENT
        assert is_doctor() is False
    
    @patch('app.utils.helpers.current_user')
    def test_is_patient(self, mock_current_user):
        """Test patient role checking."""
        mock_current_user.is_authenticated = True
        mock_current_user.role = UserRole.PATIENT
        assert is_patient() is True
        
        mock_current_user.role = UserRole.DOCTOR
        assert is_patient() is False
    
    @patch('app.utils.helpers.current_user')
    def test_is_reception_manager(self, mock_current_user):
        """Test reception manager role checking."""
        mock_current_user.is_authenticated = True
        mock_current_user.role = UserRole.RECEPTION_MANAGER
        assert is_reception_manager() is True
        
        mock_current_user.role = UserRole.PATIENT
        assert is_reception_manager() is False
    
    @patch('app.utils.helpers.current_user')
    def test_is_staff(self, mock_current_user):
        """Test staff role checking."""
        mock_current_user.is_authenticated = True
        
        # Test admin
        mock_current_user.role = UserRole.ADMIN
        assert is_staff() is True
        
        # Test doctor
        mock_current_user.role = UserRole.DOCTOR
        assert is_staff() is True
        
        # Test reception manager
        mock_current_user.role = UserRole.RECEPTION_MANAGER
        assert is_staff() is True
        
        # Test patient
        mock_current_user.role = UserRole.PATIENT
        assert is_staff() is False
    
    @patch('app.utils.helpers.current_user')
    def test_can_access_patient_data(self, mock_current_user):
        """Test patient data access permissions."""
        # Test staff access
        mock_current_user.is_authenticated = True
        mock_current_user.role = UserRole.ADMIN
        assert can_access_patient_data(123) is True
        
        # Test patient accessing own data
        mock_current_user.role = UserRole.PATIENT
        mock_current_user.id = 123
        assert can_access_patient_data(123) is True
        
        # Test patient accessing other's data
        assert can_access_patient_data(456) is False
        
        # Test unauthenticated access
        mock_current_user.is_authenticated = False
        assert can_access_patient_data(123) is False


class TestAppointmentUtils:
    """Test cases for appointment utility functions."""
    
    def test_check_appointment_conflict(self, db_session, doctor_user, patient_user, admin_user):
        """Test appointment conflict detection."""
        # Create existing appointment
        existing_appointment = Appointment(
            patient_id=patient_user.id,
            doctor_id=doctor_user.id,
            appointment_date=datetime(2024, 6, 15, 10, 0),
            duration=30,
            status=AppointmentStatus.SCHEDULED,
            fee_amount=Decimal('150.00'),
            created_by=admin_user.id
        )
        db_session.add(existing_appointment)
        db_session.commit()
        
        # Test conflict detection
        conflict_date = date(2024, 6, 15)
        conflict_time = datetime(2024, 6, 15, 10, 15).time()
        
        has_conflict = check_appointment_conflict(
            doctor_user.id, conflict_date, conflict_time, 30
        )
        assert has_conflict is True
        
        # Test no conflict
        no_conflict_time = datetime(2024, 6, 15, 11, 0).time()
        has_conflict = check_appointment_conflict(
            doctor_user.id, conflict_date, no_conflict_time, 30
        )
        assert has_conflict is False
    
    def test_calculate_appointment_fee_utils(self, db_session, doctor_user):
        """Test appointment fee calculation in utils."""
        fee = calculate_appointment_fee(doctor_user.id, 30)
        assert fee == 150.0  # Doctor's consultation fee
        
        # Test with different duration
        fee = calculate_appointment_fee(doctor_user.id, 60)
        assert fee == 300.0  # Double the fee for double duration
        
        # Test with non-existent doctor
        fee = calculate_appointment_fee(999, 30)
        assert fee == 0.0


class TestFinancialUtils:
    """Test cases for financial utility functions."""
    
    def test_financial_calculate_appointment_fee(self, db_session, doctor_user):
        """Test financial appointment fee calculation."""
        fee = financial_calculate_fee(doctor_user.id, 'consultation', 30)
        assert fee == Decimal('150.00')
        
        # Test follow-up appointment (70% of base fee)
        fee = financial_calculate_fee(doctor_user.id, 'follow_up', 30)
        assert fee == Decimal('105.00')
        
        # Test emergency appointment (150% of base fee)
        fee = financial_calculate_fee(doctor_user.id, 'emergency', 30)
        assert fee == Decimal('225.00')
        
        # Test with different duration
        fee = financial_calculate_fee(doctor_user.id, 'consultation', 60)
        assert fee == Decimal('300.00')
    
    def test_create_patient_bill(self, db_session, patient_user, sample_appointment):
        """Test patient bill creation."""
        billing = create_patient_bill(
            patient_id=patient_user.id,
            appointment_id=sample_appointment.id
        )
        
        assert billing is not None
        assert billing.patient_id == patient_user.id
        assert billing.appointment_id == sample_appointment.id
        assert billing.total_amount == sample_appointment.fee_amount
        assert billing.outstanding_balance == sample_appointment.fee_amount
        assert billing.payment_status == PaymentStatus.PENDING
    
    def test_process_payment(self, db_session, sample_billing, admin_user):
        """Test payment processing."""
        success, message, updated_billing = process_payment(
            billing_id=sample_billing.id,
            payment_amount=Decimal('50.00'),
            processed_by=admin_user.id
        )
        
        assert success is True
        assert "successfully" in message
        assert updated_billing.paid_amount == Decimal('50.00')
        assert updated_billing.outstanding_balance == Decimal('100.00')
        assert updated_billing.payment_status == PaymentStatus.PARTIAL
        
        # Test full payment
        success, message, updated_billing = process_payment(
            billing_id=sample_billing.id,
            payment_amount=Decimal('100.00'),
            processed_by=admin_user.id
        )
        
        assert success is True
        assert updated_billing.outstanding_balance == Decimal('0.00')
        assert updated_billing.payment_status == PaymentStatus.PAID
    
    def test_process_payment_validation(self, db_session, sample_billing, admin_user):
        """Test payment processing validation."""
        # Test overpayment
        success, message, billing = process_payment(
            billing_id=sample_billing.id,
            payment_amount=Decimal('200.00'),
            processed_by=admin_user.id
        )
        
        assert success is False
        assert "exceeds outstanding balance" in message
        
        # Test zero payment
        success, message, billing = process_payment(
            billing_id=sample_billing.id,
            payment_amount=Decimal('0.00'),
            processed_by=admin_user.id
        )
        
        assert success is False
        assert "greater than zero" in message
    
    def test_get_patient_outstanding_balance(self, db_session, sample_billing):
        """Test patient outstanding balance calculation."""
        balance = get_patient_outstanding_balance(sample_billing.patient_id)
        assert balance == Decimal('150.00')
    
    def test_generate_receipt_data(self, db_session, sample_billing):
        """Test receipt data generation."""
        receipt_data = generate_receipt_data(
            billing_id=sample_billing.id,
            payment_amount=Decimal('50.00')
        )
        
        assert receipt_data is not None
        assert 'receipt_number' in receipt_data
        assert receipt_data['patient_id'] == sample_billing.patient_id
        assert receipt_data['payment_amount'] == Decimal('50.00')
        assert receipt_data['total_bill'] == sample_billing.total_amount
    
    def test_process_salary_payment(self, db_session, doctor_user, admin_user):
        """Test salary payment processing."""
        success, message, salary = process_salary_payment(
            employee_id=doctor_user.id,
            base_salary=Decimal('5000.00'),
            bonus=Decimal('500.00'),
            deductions=Decimal('200.00'),
            pay_period='2024-02',
            processed_by=admin_user.id
        )
        
        assert success is True
        assert "successfully" in message
        assert salary.net_salary == Decimal('5300.00')
        assert salary.pay_period == '2024-02'
    
    def test_record_expense(self, db_session, admin_user):
        """Test expense recording."""
        transaction = record_expense(
            category='Office Supplies',
            amount=Decimal('250.00'),
            description='Printer paper and ink',
            vendor='Office Depot',
            processed_by=admin_user.id
        )
        
        assert transaction is not None
        assert transaction.transaction_type == TransactionType.EXPENSE
        assert transaction.category == 'Office Supplies'
        assert transaction.amount == Decimal('250.00')
        assert 'Vendor: Office Depot' in transaction.description


class TestMedicalRecordPermissions:
    """Test cases for medical record permission functions."""
    
    def test_can_edit_medical_record(self, db_session, doctor_user, sample_medical_record):
        """Test medical record edit permissions."""
        # Test doctor can edit their own record
        assert can_edit_medical_record(doctor_user, sample_medical_record) is True
        
        # Test doctor cannot edit other doctor's record
        other_doctor = User(username='other_doctor', email='other@test.com', role=UserRole.DOCTOR)
        other_doctor.set_password('password123')  # Set password
        db_session.add(other_doctor)
        db_session.commit()
        
        assert can_edit_medical_record(other_doctor, sample_medical_record) is False
        
        # Test non-doctor cannot edit
        patient = User(username='patient', email='patient@test.com', role=UserRole.PATIENT)
        patient.set_password('password123')  # Set password
        assert can_edit_medical_record(patient, sample_medical_record) is False
    
    @patch('app.utils.helpers.has_treated_patient')
    def test_can_view_medical_record(self, mock_has_treated, db_session, doctor_user, patient_user, admin_user):
        """Test medical record view permissions."""
        # Test admin can view all records
        assert can_view_medical_record(admin_user, patient_user.id) is True
        
        # Test doctor can view records of treated patients
        mock_has_treated.return_value = True
        assert can_view_medical_record(doctor_user, patient_user.id) is True
        
        # Test doctor cannot view records of untreated patients
        mock_has_treated.return_value = False
        assert can_view_medical_record(doctor_user, patient_user.id) is False
        
        # Test patient can view own records
        assert can_view_medical_record(patient_user, patient_user.id) is True
        
        # Test patient cannot view other's records
        other_patient = User(username='other_patient', email='other_patient@test.com', role=UserRole.PATIENT)
        other_patient.set_password('password123')  # Set password
        db_session.add(other_patient)
        db_session.commit()
        
        assert can_view_medical_record(patient_user, other_patient.id) is False
    
    def test_has_treated_patient(self, db_session, doctor_user, patient_user, sample_appointment):
        """Test patient treatment history checking."""
        # Test doctor has treated patient (appointment exists)
        assert has_treated_patient(doctor_user.id, patient_user.id) is True
        
        # Test doctor has not treated other patient
        other_patient = User(username='other_patient', email='other_patient@test.com', role=UserRole.PATIENT)
        other_patient.set_password('password123')  # Set password
        db_session.add(other_patient)
        db_session.commit()
        
        assert has_treated_patient(doctor_user.id, other_patient.id) is False