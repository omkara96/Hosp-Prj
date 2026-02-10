#!/usr/bin/env python3
"""
Check appointment data and clean up invalid references.
"""

import sys
import os
from app import create_app, db

def check_appointment_data():
    """Check and clean up appointment data."""
    app = create_app()
    
    with app.app_context():
        print("Checking appointment data...")
        
        try:
            with db.engine.connect() as connection:
                # Check existing appointments
                result = connection.execute(db.text("SELECT COUNT(*) FROM appointments")).fetchone()
                appointment_count = result[0] if result else 0
                print(f"Total appointments: {appointment_count}")
                
                if appointment_count > 0:
                    # Check which patient IDs are referenced
                    result = connection.execute(db.text("""
                        SELECT DISTINCT patient_id, COUNT(*) as count
                        FROM appointments 
                        GROUP BY patient_id
                    """)).fetchall()
                    
                    print("Patient IDs referenced in appointments:")
                    for row in result:
                        print(f"  Patient ID {row[0]}: {row[1]} appointment(s)")
                    
                    # Check which of these exist in patients_new
                    result = connection.execute(db.text("""
                        SELECT a.patient_id, COUNT(*) as count
                        FROM appointments a
                        LEFT JOIN patients_new p ON a.patient_id = p.id
                        WHERE p.id IS NULL
                        GROUP BY a.patient_id
                    """)).fetchall()
                    
                    if result:
                        print("\nOrphaned appointments (patient not in patients_new):")
                        for row in result:
                            print(f"  Patient ID {row[0]}: {row[1]} appointment(s)")
                        
                        # Delete orphaned appointments and their related data
                        print("\nDeleting orphaned appointments and related data...")
                        
                        # First delete patient billing records for orphaned appointments
                        result = connection.execute(db.text("""
                            DELETE pb FROM patient_billing pb
                            JOIN appointments a ON pb.appointment_id = a.id
                            LEFT JOIN patients_new p ON a.patient_id = p.id
                            WHERE p.id IS NULL
                        """))
                        billing_records_deleted = result.rowcount
                        print(f"Deleted {billing_records_deleted} patient billing records for orphaned appointments")
                        
                        # Then delete medical records for orphaned appointments
                        result = connection.execute(db.text("""
                            DELETE mr FROM medical_records mr
                            JOIN appointments a ON mr.appointment_id = a.id
                            LEFT JOIN patients_new p ON a.patient_id = p.id
                            WHERE p.id IS NULL
                        """))
                        medical_deleted = result.rowcount
                        print(f"Deleted {medical_deleted} medical records for orphaned appointments")
                        
                        # Then delete billing items for orphaned appointments
                        result = connection.execute(db.text("""
                            DELETE abi FROM appointment_billing_items abi
                            JOIN appointments a ON abi.appointment_id = a.id
                            LEFT JOIN patients_new p ON a.patient_id = p.id
                            WHERE p.id IS NULL
                        """))
                        billing_deleted = result.rowcount
                        print(f"Deleted {billing_deleted} billing items for orphaned appointments")
                        
                        # Finally delete the orphaned appointments
                        result = connection.execute(db.text("""
                            DELETE a FROM appointments a
                            LEFT JOIN patients_new p ON a.patient_id = p.id
                            WHERE p.id IS NULL
                        """))
                        appointments_deleted = result.rowcount
                        connection.commit()
                        print(f"Deleted {appointments_deleted} orphaned appointments")
                    else:
                        print("\nNo orphaned appointments found")
                
                print("✅ Appointment data check completed!")
                return True
                
        except Exception as e:
            print(f"❌ Error checking appointment data: {e}")
            return False

if __name__ == '__main__':
    success = check_appointment_data()
    if not success:
        sys.exit(1)