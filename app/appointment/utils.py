"""
Appointment Utilities

This module contains utility functions for appointment management,
including conflict detection, availability checking, and billing operations.
"""

from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import and_, or_
from app.models.appointment import Appointment, AppointmentStatus, AppointmentBillingItem
from app.models.user import Doctor
from app.models.financial import PatientBilling, PaymentStatus
from app.financial.utils import create_patient_bill
from app import db


def check_appointment_conflict(doctor_id, appointment_date, appointment_time, duration, exclude_appointment_id=None):
    """
    Check if there's a scheduling conflict for a doctor at the given time.
    
    Args:
        doctor_id: ID of the doctor
        appointment_date: Date of the appointment
        appointment_time: Time of the appointment
        duration: Duration in minutes
        exclude_appointment_id: ID of appointment to exclude from conflict check (for updates)
    
    Returns:
        bool: True if there's a conflict, False otherwise
    """
    # Combine date and time
    start_datetime = datetime.combine(appointment_date, appointment_time)
    end_datetime = start_datetime + timedelta(minutes=duration)
    
    # Get all scheduled appointments for this doctor
    existing_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status.in_([AppointmentStatus.SCHEDULED])
    ).all()
    
    # Exclude current appointment if updating
    if exclude_appointment_id:
        existing_appointments = [apt for apt in existing_appointments if apt.id != exclude_appointment_id]
    
    # Check each existing appointment for conflicts
    for existing_apt in existing_appointments:
        existing_start = existing_apt.appointment_date
        existing_end = existing_start + timedelta(minutes=existing_apt.duration)
        
        # Check for overlap
        if (start_datetime < existing_end and end_datetime > existing_start):
            return True
    
    return False


def get_doctor_availability(doctor_id, date):
    """
    Get available time slots for a doctor on a specific date.
    
    Args:
        doctor_id: ID of the doctor
        date: Date to check availability
    
    Returns:
        list: List of available time slots
    """
    doctor = Doctor.query.get(doctor_id)
    if not doctor or not doctor.available_hours:
        return []
    
    # Get doctor's available hours for the day
    day_name = date.strftime('%A').lower()
    if day_name not in doctor.available_hours:
        return []
    
    available_hours = doctor.available_hours[day_name]
    if not available_hours.get('available', False):
        return []
    
    start_time = datetime.strptime(available_hours['start'], '%H:%M').time()
    end_time = datetime.strptime(available_hours['end'], '%H:%M').time()
    
    # Generate 30-minute time slots
    available_slots = []
    current_time = datetime.combine(date, start_time)
    end_datetime = datetime.combine(date, end_time)
    
    while current_time < end_datetime:
        # Check if this slot conflicts with existing appointments
        if not check_appointment_conflict(doctor_id, date, current_time.time(), 30):
            available_slots.append(current_time.time())
        current_time += timedelta(minutes=30)
    
    return available_slots


def calculate_appointment_fee(doctor_id, duration=30):
    """
    Calculate appointment fee based on doctor's consultation fee and duration.
    
    Args:
        doctor_id: ID of the doctor
        duration: Duration in minutes (default: 30)
    
    Returns:
        float: Calculated fee amount
    """
    doctor = Doctor.query.get(doctor_id)
    if not doctor:
        return 0.0
    
    # Base fee is for 30 minutes, calculate proportionally
    base_fee = float(doctor.consultation_fee)
    return (base_fee * duration) / 30


def get_upcoming_appointments(user_id, role, limit=10):
    """
    Get upcoming appointments for a user based on their role.
    
    Args:
        user_id: ID of the user
        role: Role of the user (DOCTOR, PATIENT, etc.)
        limit: Maximum number of appointments to return
    
    Returns:
        list: List of upcoming appointments
    """
    now = datetime.utcnow()
    
    if role == 'DOCTOR':
        # Get appointments where user is the doctor
        appointments = Appointment.query.filter(
            Appointment.doctor_id == user_id,
            Appointment.appointment_date >= now,
            Appointment.status == AppointmentStatus.SCHEDULED
        ).order_by(Appointment.appointment_date).limit(limit).all()
    elif role == 'PATIENT':
        # Get appointments where user is the patient
        appointments = Appointment.query.filter(
            Appointment.patient_id == user_id,
            Appointment.appointment_date >= now,
            Appointment.status == AppointmentStatus.SCHEDULED
        ).order_by(Appointment.appointment_date).limit(limit).all()
    else:
        # For admin and reception, get all upcoming appointments
        appointments = Appointment.query.filter(
            Appointment.appointment_date >= now,
            Appointment.status == AppointmentStatus.SCHEDULED
        ).order_by(Appointment.appointment_date).limit(limit).all()
    
    return appointments


def get_appointment_history(user_id, role, limit=20):
    """
    Get appointment history for a user based on their role.
    
    Args:
        user_id: ID of the user
        role: Role of the user (DOCTOR, PATIENT, etc.)
        limit: Maximum number of appointments to return
    
    Returns:
        list: List of past appointments
    """
    now = datetime.utcnow()
    
    if role == 'DOCTOR':
        # Get past appointments where user is the doctor
        appointments = Appointment.query.filter(
            Appointment.doctor_id == user_id,
            or_(
                Appointment.appointment_date < now,
                Appointment.status.in_([AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED])
            )
        ).order_by(Appointment.appointment_date.desc()).limit(limit).all()
    elif role == 'PATIENT':
        # Get past appointments where user is the patient
        appointments = Appointment.query.filter(
            Appointment.patient_id == user_id,
            or_(
                Appointment.appointment_date < now,
                Appointment.status.in_([AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED])
            )
        ).order_by(Appointment.appointment_date.desc()).limit(limit).all()
    else:
        # For admin and reception, get all past appointments
        appointments = Appointment.query.filter(
            or_(
                Appointment.appointment_date < now,
                Appointment.status.in_([AppointmentStatus.COMPLETED, AppointmentStatus.CANCELLED])
            )
        ).order_by(Appointment.appointment_date.desc()).limit(limit).all()
    
    return appointments


def validate_billing_items(billing_items_data):
    """
    Validate billing items data from form submission.
    
    Args:
        billing_items_data: List of billing item data from form
    
    Returns:
        tuple: (is_valid: bool, error_message: str, validated_items: list)
    """
    validated_items = []
    
    for item_data in billing_items_data:
        description = item_data.get('description', '').strip()
        amount = item_data.get('amount')
        
        # Skip empty items
        if not description and not amount:
            continue
        
        # Validate that both description and amount are provided
        if description and not amount:
            return False, "Amount is required when description is provided.", []
        
        if amount and not description:
            return False, "Description is required when amount is provided.", []
        
        # Validate amount is positive
        try:
            amount_decimal = Decimal(str(amount))
            if amount_decimal <= 0:
                return False, "All billing item amounts must be positive.", []
        except (ValueError, TypeError):
            return False, "Invalid amount format for billing item.", []
        
        # Validate description length
        if len(description) > 200:
            return False, "Billing item description cannot exceed 200 characters.", []
        
        validated_items.append({
            'description': description,
            'amount': amount_decimal
        })
    
    return True, "", validated_items


def create_billing_items(appointment_id, billing_items_data):
    """
    Create billing items for an appointment.
    
    Args:
        appointment_id: ID of the appointment
        billing_items_data: List of validated billing item data
    
    Returns:
        int: Number of billing items created
    """
    items_created = 0
    
    for item_data in billing_items_data:
        billing_item = AppointmentBillingItem(
            appointment_id=appointment_id,
            description=item_data['description'],
            amount=item_data['amount']
        )
        db.session.add(billing_item)
        items_created += 1
    
    return items_created


def update_appointment_billing(appointment_id, new_consultation_fee=None):
    """
    Update billing record for an appointment with new total amount and create audit trail.
    
    Args:
        appointment_id: ID of the appointment
        new_consultation_fee: New consultation fee (optional)
    
    Returns:
        tuple: (success: bool, message: str)
    """
    try:
        from app.financial.utils import create_billing_audit_entry
        from flask_login import current_user
        
        appointment = Appointment.query.get(appointment_id)
        if not appointment:
            return False, "Appointment not found."
        
        # Store old values for audit trail
        old_consultation_fee = float(appointment.fee_amount or 0)
        old_total = float(appointment.get_total_billing_amount())
        
        # Update consultation fee if provided
        if new_consultation_fee is not None:
            appointment.fee_amount = new_consultation_fee
        
        # Get existing billing record
        existing_billing = PatientBilling.query.filter_by(appointment_id=appointment_id).first()
        
        if existing_billing:
            # Store old billing values for audit
            old_billing_total = float(existing_billing.total_amount)
            old_outstanding = float(existing_billing.outstanding_balance)
            
            # Calculate new total amount
            new_total = appointment.get_total_billing_amount()
            
            # Update billing record
            existing_billing.total_amount = new_total
            # Convert old_billing_total to Decimal for calculation to match new_total type
            old_billing_total_decimal = Decimal(str(old_billing_total))
            existing_billing.outstanding_balance = existing_billing.outstanding_balance + (new_total - old_billing_total_decimal)
            existing_billing.updated_at = datetime.utcnow()
            
            # Update payment status if needed
            if existing_billing.outstanding_balance > 0:
                if existing_billing.paid_amount > 0:
                    existing_billing.payment_status = PaymentStatus.PARTIAL
                else:
                    existing_billing.payment_status = PaymentStatus.PENDING
            elif existing_billing.outstanding_balance == 0:
                existing_billing.payment_status = PaymentStatus.PAID
            
            # Create audit trail entry
            old_values = {
                'consultation_fee': old_consultation_fee,
                'total_amount': old_billing_total,
                'outstanding_balance': old_outstanding
            }
            new_values = {
                'consultation_fee': float(new_consultation_fee or appointment.fee_amount),
                'total_amount': float(new_total),
                'outstanding_balance': float(existing_billing.outstanding_balance)
            }
            
            create_billing_audit_entry(
                billing_id=existing_billing.id,
                action="UPDATE",
                old_values=old_values,
                new_values=new_values,
                user_id=current_user.id if current_user.is_authenticated else None,
                notes=f"Appointment completion billing update for appointment #{appointment_id}"
            )
            
        else:
            # Create new billing record if none exists
            total_amount = appointment.get_total_billing_amount()
            from app.financial.utils import create_patient_bill
            billing = create_patient_bill(
                patient_id=appointment.patient_id,
                appointment_id=appointment_id,
                amount=total_amount,
                description=f"Medical consultation and services - Appointment #{appointment_id}"
            )
            
            # Create audit trail for new billing record
            create_billing_audit_entry(
                billing_id=billing.id,
                action="CREATE",
                new_values={
                    'consultation_fee': float(new_consultation_fee or appointment.fee_amount),
                    'total_amount': float(total_amount),
                    'outstanding_balance': float(total_amount)
                },
                user_id=current_user.id if current_user.is_authenticated else None,
                notes=f"Initial billing record created for appointment #{appointment_id}"
            )
        
        return True, "Billing updated successfully."
        
    except Exception as e:
        return False, f"Error updating billing: {str(e)}"


def process_appointment_completion_billing(appointment_id, consultation_fee, additional_items_data):
    """
    Process all billing operations for appointment completion with audit trail.
    
    Args:
        appointment_id: ID of the appointment
        consultation_fee: Updated consultation fee
        additional_items_data: List of additional billing items from form
    
    Returns:
        tuple: (success: bool, message: str, items_created: int)
    """
    try:
        from app.financial.utils import create_billing_audit_entry
        from flask_login import current_user
        
        # Validate additional billing items
        is_valid, error_msg, validated_items = validate_billing_items(additional_items_data)
        if not is_valid:
            return False, error_msg, 0
        
        # Create billing items
        items_created = create_billing_items(appointment_id, validated_items)
        
        # Update appointment billing
        success, message = update_appointment_billing(appointment_id, consultation_fee)
        if not success:
            return False, message, items_created
        
        # Create audit trail for additional billing items if any were added
        if items_created > 0:
            billing_record = PatientBilling.query.filter_by(appointment_id=appointment_id).first()
            if billing_record:
                items_summary = []
                for item in validated_items:
                    items_summary.append(f"{item['description']}: ₹{item['amount']}")
                
                create_billing_audit_entry(
                    billing_id=billing_record.id,
                    action="UPDATE",
                    user_id=current_user.id if current_user.is_authenticated else None,
                    notes=f"Added {items_created} additional billing items: {'; '.join(items_summary)}"
                )
        
        return True, "Billing processed successfully.", items_created
        
    except Exception as e:
        return False, f"Error processing billing: {str(e)}", 0