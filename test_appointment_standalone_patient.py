#!/usr/bin/env python3
"""
Test script for appointment booking with standalone patients.

This script tests the updated appointment system to ensure it works
correctly with the new StandalonePatient model.
"""

import sys
import os
from datetime import datetime, date, time, timedelta
from decimal import Decimal

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app import create_app, db
from app.models.patient import StandalonePatient, Gender
from app.models.user import User, UserRole, Doctor
from app.models.appointment import Appointment, AppointmentStatus
from app.services.patient_service import PatientService


def test_appointment_with_standalone_patient():
    """Test creating appointments with standalone patients."""
    app = create_app()
    
    with app.app_context():
        print("Testing appointment booking with standalone patients...")
        
        # 1. Create a test doctor user
        print("\n1. Creating test doctor...")
        doctor_user = User.query.filter_by(username='test_doctor').first()
        if not doctor_user:
            doctor_user = User(
                username='test_doctor',
                email='doctor@test.com',
                role=UserRole.DOCTOR
            )
            doctor_user.set_password('password123')
            db.session.add(doctor_user)
            db.session.commit()
        
        # Create doctor profile
        doctor_profile = Doctor.query.filter_by(id=doctor_user.id).first()
        if not doctor_profile:
            doctor_profile = Doctor(
                id=doctor_user.id,
                specialization='General Medicine',
                license_number='DOC123',
                consultation_fee=Decimal('100.00')
            )
            db.session.add(doctor_profile)
            db.session.commit()
        
        print(f"✓ Doctor created: {doctor_user.username} (ID: {doctor_user.id})")
        
        # 2. Create a test standalone patient
        print("\n2. Creating test standalone patient...")
        patient_data = {
            'first_name': 'John',
            'last_name': 'Doe',
            'phone': '1234567890',
            'email': 'john.doe@test.com',
            'date_of_birth': date(1990, 1, 15),
            'gender': 'MALE',
            'address': '123 Test Street',
            'emergency_contact': 'Jane Doe',
            'emergency_phone': '0987654321'
        }
        
        try:
            patient = PatientService.create_patient(patient_data)
            print(f"✓ Patient created: {patient.full_name} (ID: {patient.patient_id})")
        except Exception as e:
            # Patient might already exist, try to get it
            patient = StandalonePatient.query.filter_by(first_name='John', last_name='Doe').first()
            if not patient:
                print(f"✗ Failed to create patient: {e}")
                return False
            print(f"✓ Using existing patient: {patient.full_name} (ID: {patient.patient_id})")
        
        # 3. Create an appointment
        print("\n3. Creating appointment...")
        appointment_datetime = datetime.now() + timedelta(days=1)  # Tomorrow
        appointment_datetime = appointment_datetime.replace(hour=10, minute=0, second=0, microsecond=0)
        
        appointment = Appointment(
            patient_id=patient.id,
            doctor_id=doctor_profile.id,
            appointment_date=appointment_datetime,
            duration=30,
            fee_amount=doctor_profile.consultation_fee,
            notes='Test appointment with standalone patient',
            created_by=doctor_user.id
        )
        
        try:
            db.session.add(appointment)
            db.session.commit()
            print(f"✓ Appointment created: ID {appointment.id}")
            print(f"  Patient: {appointment.patient.full_name}")
            print(f"  Doctor: Dr. {appointment.doctor.user.username}")
            print(f"  Date: {appointment.appointment_date}")
            print(f"  Fee: ${appointment.fee_amount}")
        except Exception as e:
            print(f"✗ Failed to create appointment: {e}")
            db.session.rollback()
            return False
        
        # 4. Test appointment retrieval and relationships
        print("\n4. Testing appointment relationships...")
        
        # Test patient relationship
        retrieved_appointment = Appointment.query.get(appointment.id)
        if retrieved_appointment and retrieved_appointment.patient:
            print(f"✓ Patient relationship works: {retrieved_appointment.patient.full_name}")
        else:
            print("✗ Patient relationship failed")
            return False
        
        # Test doctor relationship
        if retrieved_appointment.doctor:
            print(f"✓ Doctor relationship works: Dr. {retrieved_appointment.doctor.user.username}")
        else:
            print("✗ Doctor relationship failed")
            return False
        
        # Test backref from patient to appointments
        patient_appointments = patient.appointments
        if patient_appointments and len(patient_appointments) > 0:
            print(f"✓ Patient backref works: {len(patient_appointments)} appointment(s)")
        else:
            print("✗ Patient backref failed")
            return False
        
        # 5. Test patient search functionality
        print("\n5. Testing patient search...")
        search_results = PatientService.search_patients({'name': 'John'})
        if search_results and len(search_results) > 0:
            print(f"✓ Patient search works: Found {len(search_results)} patient(s)")
            for p in search_results:
                print(f"  - {p.full_name} ({p.patient_id})")
        else:
            print("✗ Patient search failed")
            return False
        
        # 6. Test appointment status updates
        print("\n6. Testing appointment status updates...")
        appointment.status = AppointmentStatus.COMPLETED
        try:
            db.session.commit()
            print("✓ Appointment status update works")
        except Exception as e:
            print(f"✗ Appointment status update failed: {e}")
            return False
        
        print("\n✅ All tests passed! Appointment system works with standalone patients.")
        return True


def cleanup_test_data():
    """Clean up test data."""
    app = create_app()
    
    with app.app_context():
        print("\nCleaning up test data...")
        
        # Delete test appointments
        test_appointments = Appointment.query.join(StandalonePatient).filter(
            StandalonePatient.first_name == 'John',
            StandalonePatient.last_name == 'Doe'
        ).all()
        
        for appointment in test_appointments:
            db.session.delete(appointment)
        
        # Delete test patient
        test_patient = StandalonePatient.query.filter_by(first_name='John', last_name='Doe').first()
        if test_patient:
            db.session.delete(test_patient)
        
        # Delete test doctor
        test_doctor_profile = Doctor.query.join(User).filter(User.username == 'test_doctor').first()
        if test_doctor_profile:
            db.session.delete(test_doctor_profile)
        
        test_doctor_user = User.query.filter_by(username='test_doctor').first()
        if test_doctor_user:
            db.session.delete(test_doctor_user)
        
        try:
            db.session.commit()
            print("✓ Test data cleaned up")
        except Exception as e:
            print(f"✗ Cleanup failed: {e}")
            db.session.rollback()


if __name__ == '__main__':
    try:
        success = test_appointment_with_standalone_patient()
        if success:
            print("\n🎉 Appointment system successfully updated for standalone patients!")
        else:
            print("\n❌ Tests failed. Please check the implementation.")
            sys.exit(1)
    except Exception as e:
        print(f"\n💥 Test execution failed: {e}")
        sys.exit(1)
    finally:
        # Uncomment the next line if you want to clean up test data
        # cleanup_test_data()
        pass