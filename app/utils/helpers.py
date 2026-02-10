"""
Helper Functions

This module contains utility helper functions used throughout
the Hospital Management System application.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from flask import flash
from flask_login import current_user
from sqlalchemy import and_
from app.models.user import UserRole
from app.models.appointment import Appointment
from app.models.medical import MedicalRecord
import re


def nl2br(value):
    """
    Convert newlines to HTML line breaks.
    Handles cases where <br> tags might already exist.
    
    Args:
        value (str): Text with newlines
        
    Returns:
        str: Text with HTML line breaks
    """
    if not value:
        return ""
    
    # Convert to string and normalize line endings
    text = str(value)
    
    # Replace existing <br> and <br/> tags with newlines temporarily
    text = re.sub(r'<br\s*/?>', '\n', text, flags=re.IGNORECASE)
    
    # Remove any double newlines that might have been created
    text = re.sub(r'\n+', '\n', text)
    
    # Convert newlines to <br> tags
    text = re.sub(r'\n', '<br>', text)
    
    return text


def calculate_age(birth_date):
    """
    Calculate age from birth date.
    
    Args:
        birth_date (date): Date of birth
        
    Returns:
        int: Age in years
    """
    if not birth_date:
        return None
    
    today = datetime.now().date()
    age = today.year - birth_date.year
    
    # Adjust if birthday hasn't occurred this year
    if today < birth_date.replace(year=today.year):
        age -= 1
    
    return age


def moment():
    """
    Provide current datetime for template use.
    Similar to moment.js functionality.
    
    Returns:
        datetime: Current datetime object
    """
    return datetime.now()


def format_currency(amount):
    """
    Format decimal amount as currency string.
    
    Args:
        amount (Decimal): Amount to format
        
    Returns:
        str: Formatted currency string
    """
    if amount is None:
        return "$0.00"
    
    return f"${amount:.2f}"


def generate_appointment_slots(start_time, end_time, duration_minutes=30):
    """
    Generate available appointment time slots.
    
    Args:
        start_time (datetime): Start of availability
        end_time (datetime): End of availability
        duration_minutes (int): Duration of each slot in minutes
        
    Returns:
        list: List of datetime objects representing available slots
    """
    slots = []
    current_time = start_time
    duration = timedelta(minutes=duration_minutes)
    
    while current_time + duration <= end_time:
        slots.append(current_time)
        current_time += duration
    
    return slots


def calculate_outstanding_balance(total_amount, paid_amount):
    """
    Calculate outstanding balance from total and paid amounts.
    
    Args:
        total_amount (Decimal): Total amount due
        paid_amount (Decimal): Amount already paid
        
    Returns:
        Decimal: Outstanding balance
    """
    if not total_amount:
        total_amount = Decimal('0.00')
    if not paid_amount:
        paid_amount = Decimal('0.00')
    
    return max(total_amount - paid_amount, Decimal('0.00'))


# Permission checking helper functions

def is_admin():
    """Check if current user is an admin."""
    return current_user.is_authenticated and current_user.role == UserRole.ADMIN


def is_doctor():
    """Check if current user is a doctor."""
    return current_user.is_authenticated and current_user.role == UserRole.DOCTOR


def is_patient():
    """Check if current user is a patient."""
    return current_user.is_authenticated and current_user.role == UserRole.PATIENT


def is_reception_manager():
    """Check if current user is a reception manager."""
    return current_user.is_authenticated and current_user.role == UserRole.RECEPTION_MANAGER


def is_nurse():
    """Check if current user is a nurse."""
    return current_user.is_authenticated and current_user.role == UserRole.NURSE


def is_staff():
    """Check if current user is any type of staff (admin, doctor, nurse, or reception manager)."""
    return current_user.is_authenticated and current_user.role in [
        UserRole.ADMIN, UserRole.DOCTOR, UserRole.NURSE, UserRole.RECEPTION_MANAGER
    ]


def can_manage_users():
    """Check if current user can manage other users."""
    return is_admin()


def can_manage_appointments():
    """Check if current user can manage appointments."""
    return current_user.is_authenticated and current_user.role in [
        UserRole.ADMIN, UserRole.RECEPTION_MANAGER
    ]


def can_view_financial_data():
    """Check if current user can view financial data."""
    return current_user.is_authenticated and current_user.role in [
        UserRole.ADMIN, UserRole.RECEPTION_MANAGER
    ]


def can_manage_medical_records():
    """Check if current user can manage medical records."""
    return current_user.is_authenticated and current_user.role in [
        UserRole.ADMIN, UserRole.DOCTOR
    ]


def can_access_patient_data(patient_id=None):
    """
    Check if current user can access patient data.
    
    Args:
        patient_id (int, optional): Specific patient ID to check access for
        
    Returns:
        bool: True if user can access patient data
    """
    if not current_user.is_authenticated:
        return False
    
    # Staff can access all patient data
    if is_staff():
        return True
    
    # Patients can only access their own data
    if is_patient():
        return patient_id is None or current_user.id == patient_id
    
    return False


def can_access_appointment(appointment):
    """
    Check if current user can access a specific appointment.
    
    Args:
        appointment: Appointment object
        
    Returns:
        bool: True if user can access the appointment
    """
    if not current_user.is_authenticated or not appointment:
        return False
    
    # Admin and reception can access all appointments
    if current_user.role in [UserRole.ADMIN, UserRole.RECEPTION_MANAGER]:
        return True
    
    # Doctors can access appointments where they are the assigned doctor
    if current_user.role == UserRole.DOCTOR:
        return appointment.doctor_id == current_user.id
    
    # Patients can access their own appointments
    if current_user.role == UserRole.PATIENT:
        return appointment.patient_id == current_user.id
    
    return False


def can_book_appointment_for_patient():
    """Check if current user can book appointments for patients."""
    return current_user.is_authenticated and current_user.role in [
        UserRole.ADMIN, UserRole.DOCTOR, UserRole.RECEPTION_MANAGER
    ]


def get_accessible_user_roles():
    """
    Get list of user roles that current user can manage/view.
    
    Returns:
        list: List of UserRole values
    """
    if not current_user.is_authenticated:
        return []
    
    if is_admin():
        return [UserRole.ADMIN, UserRole.DOCTOR, UserRole.NURSE, UserRole.PATIENT, UserRole.RECEPTION_MANAGER]
    elif is_reception_manager():
        return [UserRole.PATIENT, UserRole.DOCTOR, UserRole.NURSE]  # Can view doctors, nurses, and patients
    elif is_doctor():
        return [UserRole.PATIENT]  # Can view patients
    else:
        return []  # Patients can't manage other users


# Medical Record Permission Helper Functions

def can_edit_medical_record(user, medical_record):
    """
    Check if user can edit the medical record.
    
    Args:
        user: User object to check permissions for
        medical_record: MedicalRecord object to check
        
    Returns:
        bool: True if user can edit the medical record
    """
    if not user or not user.is_authenticated or not medical_record:
        return False
    
    return (user.role == UserRole.DOCTOR and 
            medical_record.doctor_id == user.id)


def can_view_medical_record(user, patient_id):
    """
    Check if user can view patient's medical records.
    
    Args:
        user: User object to check permissions for
        patient_id (int): ID of the patient whose records to check
        
    Returns:
        bool: True if user can view the medical records
    """
    if not user or not user.is_authenticated or not patient_id:
        return False
    
    # Admin can view all medical records
    if user.role == UserRole.ADMIN:
        return True
    
    # Doctors can view records for patients they have treated
    if user.role == UserRole.DOCTOR:
        return has_treated_patient(user.id, patient_id)
    
    # Patients can view their own medical records
    if user.role == UserRole.PATIENT:
        return user.id == patient_id
    
    return False


def has_treated_patient(doctor_id, patient_id):
    """
    Check if doctor has treated the patient (has appointments with them).
    
    Args:
        doctor_id (int): ID of the doctor
        patient_id (int): ID of the patient
        
    Returns:
        bool: True if doctor has treated the patient
    """
    if not doctor_id or not patient_id:
        return False
    
    return Appointment.query.filter(
        and_(
            Appointment.doctor_id == doctor_id,
            Appointment.patient_id == patient_id
        )
    ).first() is not None


def check_medical_record_edit_permission(user, medical_record, flash_message=True):
    """
    Check if user can edit medical record and optionally flash error message.
    
    Args:
        user: User object to check permissions for
        medical_record: MedicalRecord object to check
        flash_message (bool): Whether to flash error message on failure
        
    Returns:
        bool: True if user can edit the medical record
    """
    if can_edit_medical_record(user, medical_record):
        return True
    
    if flash_message:
        flash('You can only edit medical records you created.', 'error')
    
    return False


def check_medical_record_view_permission(user, patient_id, flash_message=True):
    """
    Check if user can view patient's medical records and optionally flash error message.
    
    Args:
        user: User object to check permissions for
        patient_id (int): ID of the patient whose records to check
        flash_message (bool): Whether to flash error message on failure
        
    Returns:
        bool: True if user can view the medical records
    """
    if can_view_medical_record(user, patient_id):
        return True
    
    if flash_message:
        if user.role == UserRole.DOCTOR:
            flash('You can only view medical records for patients you have treated.', 'error')
        else:
            flash('You do not have permission to view these medical records.', 'error')
    
    return False


def check_patient_treatment_permission(user, patient_id, flash_message=True):
    """
    Check if doctor has treated the patient and optionally flash error message.
    
    Args:
        user: User object to check permissions for
        patient_id (int): ID of the patient to check
        flash_message (bool): Whether to flash error message on failure
        
    Returns:
        bool: True if doctor has treated the patient
    """
    if user.role != UserRole.DOCTOR:
        if flash_message:
            flash('Only doctors can access patient treatment information.', 'error')
        return False
    
    if has_treated_patient(user.id, patient_id):
        return True
    
    if flash_message:
        flash('You can only access patients you have treated.', 'error')
    
    return False