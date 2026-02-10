"""
Appointment Billing Utilities

This module contains utility functions for managing billing records
related to appointments, especially for cancellations.
"""

from datetime import datetime
from app import db
from app.models.financial import PatientBilling, PaymentStatus


def cancel_appointment_billing(appointment_id):
    """
    Cancel all billing records associated with an appointment.
    This applies to both CANCELLED and NO_SHOW appointments since
    the service was not provided in either case.
    
    Args:
        appointment_id (int): The ID of the appointment being cancelled/no-show
        
    Returns:
        tuple: (cancelled_bills_count, total_cleared_amount)
    """
    # Find all billing records for this appointment
    billing_records = PatientBilling.query.filter_by(appointment_id=appointment_id).all()
    
    cancelled_bills = 0
    total_cleared = 0.0
    
    print(f"DEBUG: Found {len(billing_records)} billing records for appointment {appointment_id}")
    
    for billing in billing_records:
        print(f"DEBUG: Processing billing {billing.id} - Status: {billing.payment_status.value}, Outstanding: ${billing.outstanding_balance}")
        
        # Only update if not already cancelled
        if billing.payment_status != PaymentStatus.CANCELLED:
            billing.payment_status = PaymentStatus.CANCELLED
            cancelled_bills += 1
            print(f"DEBUG: Changed status to CANCELLED")
        
        # Clear outstanding balance
        if billing.outstanding_balance > 0:
            total_cleared += float(billing.outstanding_balance)
            billing.outstanding_balance = 0.00
            print(f"DEBUG: Cleared outstanding balance")
        
        # Update timestamp
        billing.updated_at = datetime.utcnow()
    
    return cancelled_bills, total_cleared


def fix_all_cancelled_appointment_billing():
    """
    Fix billing records for all cancelled and no-show appointments.
    This function finds all cancelled and no-show appointments and ensures their
    billing records are properly marked as cancelled.
    
    Returns:
        tuple: (total_updated, total_cleared)
    """
    from app.models.appointment import Appointment, AppointmentStatus
    
    # Find all cancelled and no-show appointments
    non_service_appointments = Appointment.query.filter(
        Appointment.status.in_([AppointmentStatus.CANCELLED, AppointmentStatus.NO_SHOW])
    ).all()
    
    total_updated = 0
    total_cleared = 0.0
    
    print(f"DEBUG: Found {len(non_service_appointments)} cancelled/no-show appointments")
    
    for appointment in non_service_appointments:
        cancelled_bills, cleared_amount = cancel_appointment_billing(appointment.id)
        total_updated += cancelled_bills
        total_cleared += cleared_amount
    
    if total_updated > 0:
        db.session.commit()
        print(f"DEBUG: Fixed {total_updated} billing records, cleared ${total_cleared:.2f}")
    
    return total_updated, total_cleared