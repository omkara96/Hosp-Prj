"""
Data Migration Utilities

This module contains utility functions for data migrations and fixes.
"""

from datetime import datetime
from app import db
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import PatientBilling, PaymentStatus


def fix_cancelled_appointment_billing():
    """
    Fix billing records for cancelled appointments.
    
    This function:
    1. Finds all cancelled appointments
    2. Updates their billing records to CANCELLED status
    3. Sets outstanding balance to 0.00
    4. Updates the timestamp
    
    Returns:
        dict: Summary of changes made
    """
    
    # Find all cancelled appointments with billing records
    cancelled_appointments = db.session.query(Appointment).filter(
        Appointment.status == AppointmentStatus.CANCELLED
    ).all()
    
    if not cancelled_appointments:
        return {
            'success': True,
            'message': 'No cancelled appointments found',
            'appointments_processed': 0,
            'billing_records_updated': 0,
            'outstanding_cleared': 0.0
        }
    
    total_updated = 0
    total_outstanding_cleared = 0.0
    
    try:
        for appointment in cancelled_appointments:
            # Find billing records for this appointment
            billing_records = PatientBilling.query.filter_by(
                appointment_id=appointment.id
            ).all()
            
            for billing in billing_records:
                needs_update = False
                
                # Update status if not already cancelled
                if billing.payment_status != PaymentStatus.CANCELLED:
                    billing.payment_status = PaymentStatus.CANCELLED
                    needs_update = True
                
                # Clear outstanding balance if any
                if billing.outstanding_balance > 0:
                    total_outstanding_cleared += float(billing.outstanding_balance)
                    billing.outstanding_balance = 0.00
                    needs_update = True
                
                # Update timestamp if changes were made
                if needs_update:
                    billing.updated_at = datetime.utcnow()
                    total_updated += 1
        
        # Commit all changes
        db.session.commit()
        
        return {
            'success': True,
            'message': 'Billing records updated successfully',
            'appointments_processed': len(cancelled_appointments),
            'billing_records_updated': total_updated,
            'outstanding_cleared': total_outstanding_cleared
        }
        
    except Exception as e:
        db.session.rollback()
        return {
            'success': False,
            'message': f'Error updating billing records: {str(e)}',
            'appointments_processed': 0,
            'billing_records_updated': 0,
            'outstanding_cleared': 0.0
        }


def verify_cancelled_appointment_billing():
    """
    Verify that all cancelled appointments have properly cancelled billing records.
    
    Returns:
        dict: Verification results
    """
    
    # Check for cancelled appointments with non-cancelled billing
    problematic_status = db.session.query(PatientBilling).join(
        Appointment, PatientBilling.appointment_id == Appointment.id
    ).filter(
        Appointment.status == AppointmentStatus.CANCELLED,
        PatientBilling.payment_status != PaymentStatus.CANCELLED
    ).count()
    
    # Check for cancelled appointments with outstanding balances
    problematic_balance = db.session.query(PatientBilling).join(
        Appointment, PatientBilling.appointment_id == Appointment.id
    ).filter(
        Appointment.status == AppointmentStatus.CANCELLED,
        PatientBilling.outstanding_balance > 0
    ).count()
    
    # Get total cancelled appointments
    total_cancelled = Appointment.query.filter_by(
        status=AppointmentStatus.CANCELLED
    ).count()
    
    return {
        'total_cancelled_appointments': total_cancelled,
        'billing_status_issues': problematic_status,
        'billing_balance_issues': problematic_balance,
        'is_consistent': problematic_status == 0 and problematic_balance == 0
    }


def get_billing_summary_for_cancelled_appointments():
    """
    Get a summary of billing records for cancelled appointments.
    
    Returns:
        dict: Summary information
    """
    
    # Get all billing records for cancelled appointments
    billing_records = db.session.query(PatientBilling).join(
        Appointment, PatientBilling.appointment_id == Appointment.id
    ).filter(
        Appointment.status == AppointmentStatus.CANCELLED
    ).all()
    
    summary = {
        'total_records': len(billing_records),
        'by_status': {},
        'total_outstanding': 0.0,
        'total_amount': 0.0,
        'total_paid': 0.0
    }
    
    for billing in billing_records:
        # Count by status
        status = billing.payment_status.value
        summary['by_status'][status] = summary['by_status'].get(status, 0) + 1
        
        # Sum amounts
        summary['total_outstanding'] += float(billing.outstanding_balance)
        summary['total_amount'] += float(billing.total_amount)
        summary['total_paid'] += float(billing.paid_amount)
    
    return summary