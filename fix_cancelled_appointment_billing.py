#!/usr/bin/env python3
"""
One-time Data Migration Script: Fix Cancelled Appointment Billing

This script updates billing records for cancelled appointments to:
1. Set payment_status to CANCELLED
2. Set outstanding_balance to 0.00
3. Update the updated_at timestamp

Run this script once to fix existing data inconsistencies.
"""

import os
import sys
from datetime import datetime

# Add the app directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import PatientBilling, PaymentStatus


def fix_cancelled_appointment_billing():
    """Fix billing records for cancelled appointments."""
    
    print("=" * 60)
    print("CANCELLED APPOINTMENT BILLING FIX SCRIPT")
    print("=" * 60)
    print()
    
    # Create Flask app context
    app = create_app()
    
    with app.app_context():
        try:
            # Find all cancelled appointments
            cancelled_appointments = Appointment.query.filter_by(
                status=AppointmentStatus.CANCELLED
            ).all()
            
            print(f"Found {len(cancelled_appointments)} cancelled appointments")
            print()
            
            if not cancelled_appointments:
                print("No cancelled appointments found. Nothing to fix.")
                return
            
            # Track statistics
            total_billing_records = 0
            updated_billing_records = 0
            total_outstanding_cleared = 0.0
            
            # Process each cancelled appointment
            for appointment in cancelled_appointments:
                print(f"Processing Appointment ID: {appointment.id}")
                print(f"  Patient: {appointment.patient.user.username}")
                print(f"  Doctor: Dr. {appointment.doctor.user.username}")
                print(f"  Date: {appointment.appointment_date}")
                
                # Find associated billing records
                billing_records = PatientBilling.query.filter_by(
                    appointment_id=appointment.id
                ).all()
                
                if not billing_records:
                    print("  No billing records found")
                    print()
                    continue
                
                print(f"  Found {len(billing_records)} billing record(s)")
                total_billing_records += len(billing_records)
                
                # Process each billing record
                for billing in billing_records:
                    print(f"    Billing ID: {billing.id}")
                    print(f"    Current Status: {billing.payment_status.value}")
                    print(f"    Outstanding Balance: ${billing.outstanding_balance}")
                    
                    # Check if billing needs to be updated
                    needs_update = False
                    
                    if billing.payment_status != PaymentStatus.CANCELLED:
                        billing.payment_status = PaymentStatus.CANCELLED
                        needs_update = True
                        print(f"    → Status changed to: CANCELLED")
                    
                    if billing.outstanding_balance > 0:
                        total_outstanding_cleared += float(billing.outstanding_balance)
                        billing.outstanding_balance = 0.00
                        needs_update = True
                        print(f"    → Outstanding balance cleared")
                    
                    if needs_update:
                        billing.updated_at = datetime.utcnow()
                        updated_billing_records += 1
                        print(f"    → Updated timestamp")
                    else:
                        print(f"    → No changes needed")
                
                print()
            
            # Show summary before committing
            print("=" * 60)
            print("SUMMARY OF CHANGES")
            print("=" * 60)
            print(f"Cancelled appointments processed: {len(cancelled_appointments)}")
            print(f"Total billing records found: {total_billing_records}")
            print(f"Billing records to be updated: {updated_billing_records}")
            print(f"Total outstanding balance to clear: ${total_outstanding_cleared:.2f}")
            print()
            
            if updated_billing_records == 0:
                print("No billing records need updating. All data is already consistent.")
                return
            
            # Confirm before committing
            while True:
                confirm = input("Do you want to commit these changes? (yes/no): ").lower().strip()
                if confirm in ['yes', 'y']:
                    break
                elif confirm in ['no', 'n']:
                    print("Changes cancelled. No data was modified.")
                    return
                else:
                    print("Please enter 'yes' or 'no'")
            
            # Commit the changes
            db.session.commit()
            
            print()
            print("=" * 60)
            print("CHANGES COMMITTED SUCCESSFULLY!")
            print("=" * 60)
            print(f"✅ Updated {updated_billing_records} billing records")
            print(f"✅ Cleared ${total_outstanding_cleared:.2f} in outstanding balances")
            print(f"✅ All billing records for cancelled appointments are now consistent")
            print()
            
        except Exception as e:
            # Rollback on error
            db.session.rollback()
            print()
            print("=" * 60)
            print("ERROR OCCURRED!")
            print("=" * 60)
            print(f"❌ Error: {str(e)}")
            print("❌ All changes have been rolled back")
            print("❌ No data was modified")
            print()
            raise


def verify_fix():
    """Verify that the fix was applied correctly."""
    
    print("=" * 60)
    print("VERIFICATION")
    print("=" * 60)
    
    app = create_app()
    
    with app.app_context():
        # Check for any cancelled appointments with non-cancelled billing
        problematic_records = db.session.query(PatientBilling).join(
            Appointment, PatientBilling.appointment_id == Appointment.id
        ).filter(
            Appointment.status == AppointmentStatus.CANCELLED,
            PatientBilling.payment_status != PaymentStatus.CANCELLED
        ).all()
        
        if problematic_records:
            print(f"❌ Found {len(problematic_records)} billing records that still need fixing:")
            for billing in problematic_records:
                print(f"   - Billing ID {billing.id}: Status = {billing.payment_status.value}")
        else:
            print("✅ All billing records for cancelled appointments are properly set to CANCELLED")
        
        # Check for any cancelled appointments with outstanding balances
        outstanding_records = db.session.query(PatientBilling).join(
            Appointment, PatientBilling.appointment_id == Appointment.id
        ).filter(
            Appointment.status == AppointmentStatus.CANCELLED,
            PatientBilling.outstanding_balance > 0
        ).all()
        
        if outstanding_records:
            print(f"❌ Found {len(outstanding_records)} billing records with outstanding balances:")
            for billing in outstanding_records:
                print(f"   - Billing ID {billing.id}: Outstanding = ${billing.outstanding_balance}")
        else:
            print("✅ All billing records for cancelled appointments have zero outstanding balance")
        
        print()


if __name__ == "__main__":
    print("Hospital Management System - Data Migration Script")
    print("This script will fix billing records for cancelled appointments")
    print()
    
    try:
        # Run the fix
        fix_cancelled_appointment_billing()
        
        # Verify the fix
        verify_fix()
        
        print("Script completed successfully!")
        
    except KeyboardInterrupt:
        print("\n\nScript interrupted by user. No changes were made.")
    except Exception as e:
        print(f"\nScript failed with error: {str(e)}")
        sys.exit(1)