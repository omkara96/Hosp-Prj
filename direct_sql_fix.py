#!/usr/bin/env python3
"""
Direct SQL fix for cancelled appointment billing
This script uses raw SQL to ensure the update happens
"""

import os
import sys
from datetime import datetime

# Add the app directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db

def direct_sql_fix():
    """Use direct SQL to fix billing records for cancelled appointments."""
    
    app = create_app()
    
    with app.app_context():
        print("=" * 60)
        print("DIRECT SQL FIX FOR CANCELLED APPOINTMENT BILLING")
        print("=" * 60)
        
        try:
            # First, let's see what we're dealing with
            check_query = """
            SELECT 
                pb.id as billing_id,
                pb.payment_status,
                pb.outstanding_balance,
                pb.total_amount,
                a.id as appointment_id,
                a.status as appointment_status
            FROM patient_billing pb
            JOIN appointments a ON pb.appointment_id = a.id
            WHERE a.status = 'CANCELLED'
            """
            
            result = db.session.execute(check_query)
            records = result.fetchall()
            
            print(f"Found {len(records)} billing records for cancelled appointments:")
            print()
            
            needs_fix = []
            for record in records:
                billing_id, status, outstanding, total, apt_id, apt_status = record
                print(f"Billing ID: {billing_id}")
                print(f"  Appointment ID: {apt_id}")
                print(f"  Appointment Status: {apt_status}")
                print(f"  Billing Status: {status}")
                print(f"  Outstanding: ${outstanding}")
                print(f"  Total: ${total}")
                
                if status != 'CANCELLED' or outstanding > 0:
                    needs_fix.append(billing_id)
                    print("  ❌ NEEDS FIX")
                else:
                    print("  ✅ OK")
                print()
            
            if not needs_fix:
                print("✅ All billing records are already correct!")
                return
            
            print(f"Found {len(needs_fix)} billing records that need fixing.")
            print()
            
            # Confirm before proceeding
            confirm = input("Do you want to fix these records? (yes/no): ").lower().strip()
            if confirm not in ['yes', 'y']:
                print("Operation cancelled.")
                return
            
            # Apply the fix using raw SQL
            update_query = """
            UPDATE patient_billing 
            SET 
                payment_status = 'CANCELLED',
                outstanding_balance = 0.00,
                updated_at = :updated_at
            WHERE id IN (
                SELECT pb.id 
                FROM patient_billing pb
                JOIN appointments a ON pb.appointment_id = a.id
                WHERE a.status = 'CANCELLED'
                AND (pb.payment_status != 'CANCELLED' OR pb.outstanding_balance > 0)
            )
            """
            
            # Execute the update
            result = db.session.execute(update_query, {'updated_at': datetime.utcnow()})
            updated_count = result.rowcount
            
            # Commit the changes
            db.session.commit()
            
            print("=" * 60)
            print("FIX COMPLETED!")
            print("=" * 60)
            print(f"✅ Updated {updated_count} billing records")
            print("✅ All billing records for cancelled appointments are now:")
            print("   - Status: CANCELLED")
            print("   - Outstanding Balance: $0.00")
            print()
            
            # Verify the fix
            verify_query = """
            SELECT COUNT(*) as count
            FROM patient_billing pb
            JOIN appointments a ON pb.appointment_id = a.id
            WHERE a.status = 'CANCELLED'
            AND (pb.payment_status != 'CANCELLED' OR pb.outstanding_balance > 0)
            """
            
            result = db.session.execute(verify_query)
            remaining_issues = result.fetchone()[0]
            
            if remaining_issues == 0:
                print("✅ VERIFICATION PASSED: All issues have been resolved!")
            else:
                print(f"⚠️  VERIFICATION WARNING: {remaining_issues} issues still remain")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ ERROR: {str(e)}")
            print("All changes have been rolled back.")
            raise

if __name__ == "__main__":
    direct_sql_fix()