#!/usr/bin/env python3
"""
Quick diagnostic script to check billing status for cancelled appointments
"""

import os
import sys

# Add the app directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import PatientBilling, PaymentStatus

def check_billing_status():
    """Check current billing status for cancelled appointments."""
    
    app = create_app()
    
    with app.app_context():
        print("=" * 60)
        print("BILLING STATUS DIAGNOSTIC")
        print("=" * 60)
        
        # Find all cancelled appointments
        cancelled_appointments = Appointment.query.filter_by(
            status=AppointmentStatus.CANCELLED
        ).all()
        
        print(f"Total cancelled appointments: {len(cancelled_appointments)}")
        print()
        
        if not cancelled_appointments:
            print("No cancelled appointments found.")
            return
        
        # Check each cancelled appointment
        for appointment in cancelled_appointments:
            print(f"Appointment ID: {appointment.id}")
            print(f"  Status: {appointment.status.value}")
            print(f"  Patient: {appointment.patient.user.username}")
            print(f"  Date: {appointment.appointment_date}")
            
            # Find billing records
            billing_records = PatientBilling.query.filter_by(
                appointment_id=appointment.id
            ).all()
            
            if billing_records:
                print(f"  Billing Records: {len(billing_records)}")
                for billing in billing_records:
                    print(f"    Billing ID: {billing.id}")
                    print(f"    Status: {billing.payment_status.value}")
                    print(f"    Outstanding: ${billing.outstanding_balance}")
                    print(f"    Total: ${billing.total_amount}")
                    print(f"    Paid: ${billing.paid_amount}")
            else:
                print("  No billing records found")
            print()
        
        # Summary
        print("=" * 60)
        print("SUMMARY")
        print("=" * 60)
        
        # Count billing records by status
        all_billing = PatientBilling.query.join(
            Appointment, PatientBilling.appointment_id == Appointment.id
        ).filter(
            Appointment.status == AppointmentStatus.CANCELLED
        ).all()
        
        status_counts = {}
        total_outstanding = 0
        
        for billing in all_billing:
            status = billing.payment_status.value
            status_counts[status] = status_counts.get(status, 0) + 1
            total_outstanding += float(billing.outstanding_balance)
        
        print(f"Total billing records for cancelled appointments: {len(all_billing)}")
        print("Status breakdown:")
        for status, count in status_counts.items():
            print(f"  {status}: {count}")
        print(f"Total outstanding balance: ${total_outstanding:.2f}")
        
        # Check if fix is needed
        needs_fix = any(
            billing.payment_status != PaymentStatus.CANCELLED or billing.outstanding_balance > 0
            for billing in all_billing
        )
        
        print()
        if needs_fix:
            print("❌ ISSUES FOUND - Billing records need to be fixed")
            print("Run the fix script: python fix_cancelled_appointment_billing.py")
        else:
            print("✅ All billing records are consistent")

if __name__ == "__main__":
    check_billing_status()