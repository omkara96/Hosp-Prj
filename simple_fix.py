#!/usr/bin/env python3
"""
Simple fix for cancelled appointment billing - No SQL, just ORM
"""

import os
import sys
from datetime import datetime

# Add the app directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from app import create_app, db
    from app.models.appointment import Appointment, AppointmentStatus
    from app.models.financial import PatientBilling, PaymentStatus
except ImportError as e:
    print(f"Import error: {e}")
    print("Make sure you're running this from the project root directory")
    sys.exit(1)

def simple_fix():
    """Simple fix using ORM only."""
    
    print("=" * 50)
    print("SIMPLE BILLING FIX")
    print("=" * 50)
    
    app = create_app()
    
    with app.app_context():
        try:
            # Find cancelled appointments
            cancelled_appointments = Appointment.query.filter_by(
                status=AppointmentStatus.CANCELLED
            ).all()
            
            print(f"Found {len(cancelled_appointments)} cancelled appointments")
            
            if not cancelled_appointments:
                print("No cancelled appointments found.")
                return
            
            # Process billing records
            total_updated = 0
            total_cleared = 0.0
            
            for appointment in cancelled_appointments:
                print(f"\nProcessing appointment {appointment.id}...")
                
                # Find billing records
                billing_records = PatientBilling.query.filter_by(
                    appointment_id=appointment.id
                ).all()
                
                for billing in billing_records:
                    print(f"  Billing {billing.id}: {billing.payment_status.value}, ${billing.outstanding_balance}")
                    
                    updated = False
                    
                    if billing.payment_status != PaymentStatus.CANCELLED:
                        billing.payment_status = PaymentStatus.CANCELLED
                        updated = True
                        print(f"    → Status changed to CANCELLED")
                    
                    if billing.outstanding_balance > 0:
                        total_cleared += float(billing.outstanding_balance)
                        billing.outstanding_balance = 0.00
                        updated = True
                        print(f"    → Outstanding balance cleared")
                    
                    if updated:
                        billing.updated_at = datetime.utcnow()
                        total_updated += 1
                        print(f"    → Updated")
                    else:
                        print(f"    → Already correct")
            
            if total_updated == 0:
                print("\n✅ All billing records are already correct!")
                return
            
            print(f"\n📊 SUMMARY:")
            print(f"   Records to update: {total_updated}")
            print(f"   Amount to clear: ${total_cleared:.2f}")
            
            # Confirm
            confirm = input("\nApply these changes? (yes/no): ").lower().strip()
            if confirm not in ['yes', 'y']:
                print("Cancelled.")
                return
            
            # Commit changes
            db.session.commit()
            
            print(f"\n✅ SUCCESS!")
            print(f"   Updated {total_updated} billing records")
            print(f"   Cleared ${total_cleared:.2f} in outstanding balances")
            
            # Verify
            print("\n🔍 Verifying...")
            remaining = PatientBilling.query.join(Appointment).filter(
                Appointment.status == AppointmentStatus.CANCELLED,
                PatientBilling.payment_status != PaymentStatus.CANCELLED
            ).count()
            
            outstanding = PatientBilling.query.join(Appointment).filter(
                Appointment.status == AppointmentStatus.CANCELLED,
                PatientBilling.outstanding_balance > 0
            ).count()
            
            if remaining == 0 and outstanding == 0:
                print("✅ All issues resolved!")
            else:
                print(f"⚠️  Still have {remaining} status issues and {outstanding} balance issues")
            
        except Exception as e:
            db.session.rollback()
            print(f"\n❌ ERROR: {e}")
            print("Changes rolled back.")
            raise

if __name__ == "__main__":
    simple_fix()