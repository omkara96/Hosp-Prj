#!/usr/bin/env python3
"""
Test Patient Data Migration

This script tests the patient data migration functionality to ensure
it works correctly before running on production data.
"""

import os
import sys
import tempfile
import shutil
from datetime import datetime, date

# Add the app directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.user import User, UserRole, ApprovalStatus
from app.models.patient import StandalonePatient
from app.utils.patient_migration import PatientDataMigrator, PatientMigrationError
from sqlalchemy import text


def create_test_data():
    """Create test patient data for migration testing."""
    print("Creating test patient data...")
    
    # Create test patient users
    test_patients = [
        {
            'username': 'john_doe',
            'email': 'john.doe@example.com',
            'phone': '1234567890',
            'date_of_birth': date(1990, 5, 15),
            'gender': 'MALE',
            'address': '123 Main St, City, State',
            'emergency_contact': 'Jane Doe',
            'medical_history': 'No known allergies'
        },
        {
            'username': 'jane_smith',
            'email': 'jane.smith@example.com',
            'phone': '0987654321',
            'date_of_birth': date(1985, 8, 22),
            'gender': 'FEMALE',
            'address': '456 Oak Ave, City, State',
            'emergency_contact': 'John Smith',
            'medical_history': 'Allergic to penicillin'
        },
        {
            'username': 'patient_test',
            'email': 'test@example.com',
            'phone': '5555555555',
            'date_of_birth': date(1975, 12, 1),
            'gender': 'OTHER',
            'address': None,
            'emergency_contact': None,
            'medical_history': None
        }
    ]
    
    created_users = []
    created_patients = []
    
    for patient_data in test_patients:
        # Create user
        user = User(
            username=patient_data['username'],
            email=patient_data['email'],
            role=UserRole.PATIENT,
            is_active=True,
            approval_status=ApprovalStatus.APPROVED,
            created_at=datetime.utcnow()
        )
        user.set_password('testpassword123')
        
        db.session.add(user)
        db.session.flush()  # Get the user ID
        
        # Create patient profile using the old model structure
        # We need to insert directly into the patients table since we're testing migration
        patient_insert = text("""
            INSERT INTO patients (
                id, date_of_birth, gender, phone, address, 
                emergency_contact, medical_history
            ) VALUES (
                :user_id, :date_of_birth, :gender, :phone, :address,
                :emergency_contact, :medical_history
            )
        """)
        
        db.session.execute(patient_insert, {
            'user_id': user.id,
            'date_of_birth': patient_data['date_of_birth'],
            'gender': patient_data['gender'],
            'phone': patient_data['phone'],
            'address': patient_data['address'],
            'emergency_contact': patient_data['emergency_contact'],
            'medical_history': patient_data['medical_history']
        })
        
        created_users.append(user)
        created_patients.append({
            'user_id': user.id,
            'patient_id': user.id,  # In old model, patient.id == user.id
            'username': user.username
        })
    
    db.session.commit()
    print(f"Created {len(created_users)} test patient users")
    
    return created_users, created_patients


def create_test_relationships(patient_data):
    """Create test appointments, medical records, and billing for patients."""
    print("Creating test relationships...")
    
    # Create a test doctor first
    doctor_user = User(
        username='test_doctor',
        email='doctor@example.com',
        role=UserRole.DOCTOR,
        is_active=True,
        approval_status=ApprovalStatus.APPROVED
    )
    doctor_user.set_password('testpassword123')
    db.session.add(doctor_user)
    db.session.flush()
    
    # Create doctor profile
    doctor_insert = text("""
        INSERT INTO doctors (
            id, specialization, license_number, phone, consultation_fee
        ) VALUES (
            :user_id, :specialization, :license_number, :phone, :consultation_fee
        )
    """)
    
    db.session.execute(doctor_insert, {
        'user_id': doctor_user.id,
        'specialization': 'General Medicine',
        'license_number': 'DOC123456',
        'phone': '1111111111',
        'consultation_fee': 500.00
    })
    
    relationships_created = {
        'appointments': 0,
        'medical_records': 0,
        'billing_records': 0
    }
    
    for patient in patient_data:
        patient_id = patient['patient_id']
        
        # Create test appointment
        appointment_insert = text("""
            INSERT INTO appointments (
                patient_id, doctor_id, appointment_date, duration, status,
                fee_amount, notes, created_by, created_at, updated_at
            ) VALUES (
                :patient_id, :doctor_id, :appointment_date, :duration, :status,
                :fee_amount, :notes, :created_by, :created_at, :updated_at
            )
        """)
        
        db.session.execute(appointment_insert, {
            'patient_id': patient_id,
            'doctor_id': doctor_user.id,
            'appointment_date': datetime(2024, 1, 15, 10, 0),
            'duration': 30,
            'status': 'COMPLETED',
            'fee_amount': 500.00,
            'notes': f'Test appointment for {patient["username"]}',
            'created_by': doctor_user.id,
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        })
        relationships_created['appointments'] += 1
        
        # Create test medical record
        medical_record_insert = text("""
            INSERT INTO medical_records (
                patient_id, doctor_id, diagnosis, treatment, prescription,
                notes, follow_up_required, record_date, created_at, updated_at
            ) VALUES (
                :patient_id, :doctor_id, :diagnosis, :treatment, :prescription,
                :notes, :follow_up_required, :record_date, :created_at, :updated_at
            )
        """)
        
        db.session.execute(medical_record_insert, {
            'patient_id': patient_id,
            'doctor_id': doctor_user.id,
            'diagnosis': f'Test diagnosis for {patient["username"]}',
            'treatment': 'Rest and medication',
            'prescription': 'Test medication 2x daily',
            'notes': 'Test medical record',
            'follow_up_required': False,
            'record_date': datetime.utcnow(),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        })
        relationships_created['medical_records'] += 1
        
        # Create test billing record
        billing_insert = text("""
            INSERT INTO patient_billing (
                patient_id, total_amount, paid_amount, outstanding_balance,
                payment_status, billing_date, created_at, updated_at
            ) VALUES (
                :patient_id, :total_amount, :paid_amount, :outstanding_balance,
                :payment_status, :billing_date, :created_at, :updated_at
            )
        """)
        
        db.session.execute(billing_insert, {
            'patient_id': patient_id,
            'total_amount': 500.00,
            'paid_amount': 500.00,
            'outstanding_balance': 0.00,
            'payment_status': 'PAID',
            'billing_date': datetime.utcnow(),
            'created_at': datetime.utcnow(),
            'updated_at': datetime.utcnow()
        })
        relationships_created['billing_records'] += 1
    
    db.session.commit()
    print(f"Created relationships: {relationships_created}")
    
    return relationships_created


def test_migration():
    """Test the patient data migration."""
    print("\n" + "="*50)
    print("TESTING PATIENT DATA MIGRATION")
    print("="*50)
    
    try:
        # Step 1: Create test data
        users, patients = create_test_data()
        relationships = create_test_relationships(patients)
        
        # Step 2: Verify test data was created
        print("\nVerifying test data...")
        patient_count = db.session.execute(text("""
            SELECT COUNT(*) FROM patients p
            JOIN users u ON p.id = u.id
            WHERE u.role = 'PATIENT'
        """)).scalar()
        print(f"Patient users in database: {patient_count}")
        
        # Step 3: Run migration
        print("\nRunning migration...")
        migrator = PatientDataMigrator()
        results = migrator.perform_full_migration()
        
        print("\nMigration Results:")
        for key, value in results.items():
            print(f"  {key.replace('_', ' ').title()}: {value}")
        
        # Step 4: Validate migration
        print("\nValidating migration...")
        validation = migrator.validate_migration()
        
        print("\nValidation Results:")
        all_passed = True
        for key, value in validation.items():
            if key == 'validation_error':
                print(f"  ✗ VALIDATION ERROR OCCURRED")
                all_passed = False
            else:
                status = "✓ PASS" if value else "✗ FAIL"
                print(f"  {status} {key.replace('_', ' ').title()}")
                if not value:
                    all_passed = False
        
        # Step 5: Verify specific data
        print("\nVerifying migrated data...")
        
        # Check standalone patients
        standalone_patients = db.session.execute(text("""
            SELECT patient_id, first_name, last_name, email, phone
            FROM patients_new
            ORDER BY patient_id
        """)).fetchall()
        
        print(f"\nStandalone patients created: {len(standalone_patients)}")
        for patient in standalone_patients:
            print(f"  {patient.patient_id}: {patient.first_name} {patient.last_name} ({patient.email})")
        
        # Check relationships
        appointments_count = db.session.execute(text("""
            SELECT COUNT(*) FROM appointments a
            JOIN patients_new p ON a.patient_id = p.id
        """)).scalar()
        print(f"\nAppointments linked to new patients: {appointments_count}")
        
        medical_count = db.session.execute(text("""
            SELECT COUNT(*) FROM medical_records mr
            JOIN patients_new p ON mr.patient_id = p.id
        """)).scalar()
        print(f"Medical records linked to new patients: {medical_count}")
        
        billing_count = db.session.execute(text("""
            SELECT COUNT(*) FROM patient_billing pb
            JOIN patients_new p ON pb.patient_id = p.id
        """)).scalar()
        print(f"Billing records linked to new patients: {billing_count}")
        
        # Check disabled users
        disabled_users = db.session.execute(text("""
            SELECT COUNT(*) FROM users
            WHERE role = 'PATIENT' AND is_active = FALSE
        """)).scalar()
        print(f"Patient users disabled: {disabled_users}")
        
        print("\n" + "="*50)
        if all_passed:
            print("✓ MIGRATION TEST COMPLETED SUCCESSFULLY")
        else:
            print("✗ MIGRATION TEST FAILED")
        print("="*50)
        
        return all_passed
        
    except Exception as e:
        print(f"\n✗ MIGRATION TEST FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def cleanup_test_data():
    """Clean up test data after testing."""
    print("\nCleaning up test data...")
    
    try:
        # Delete test data in reverse order of dependencies
        db.session.execute(text("DELETE FROM patient_billing WHERE patient_id IN (SELECT id FROM patients_new)"))
        db.session.execute(text("DELETE FROM medical_records WHERE patient_id IN (SELECT id FROM patients_new)"))
        db.session.execute(text("DELETE FROM appointments WHERE patient_id IN (SELECT id FROM patients_new)"))
        db.session.execute(text("DELETE FROM patients_new"))
        db.session.execute(text("DELETE FROM doctors WHERE id IN (SELECT id FROM users WHERE username = 'test_doctor')"))
        db.session.execute(text("DELETE FROM patients WHERE id IN (SELECT id FROM users WHERE role = 'PATIENT')"))
        db.session.execute(text("DELETE FROM users WHERE role = 'PATIENT' OR username = 'test_doctor'"))
        
        db.session.commit()
        print("Test data cleaned up successfully")
        
    except Exception as e:
        print(f"Error cleaning up test data: {str(e)}")
        db.session.rollback()


def main():
    """Main function to run the migration test."""
    # Create Flask app context
    app = create_app()
    
    with app.app_context():
        try:
            success = test_migration()
            
            # Always try to clean up, even if test failed
            cleanup_test_data()
            
            sys.exit(0 if success else 1)
            
        except KeyboardInterrupt:
            print("\nTest cancelled by user")
            cleanup_test_data()
            sys.exit(1)
        except Exception as e:
            print(f"\nUnexpected error: {str(e)}")
            cleanup_test_data()
            sys.exit(1)


if __name__ == "__main__":
    main()