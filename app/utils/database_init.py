"""
Database Initialization and Seeding Utilities

This module provides functions for initializing the database schema,
seeding sample data for development and testing, and creating
the initial admin user.
"""

import os
import logging
from datetime import datetime, date, timedelta
from decimal import Decimal
from flask import current_app
from werkzeug.security import generate_password_hash

from app import db
from app.models.user import User, Doctor, Patient, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import Transaction, Salary, PatientBilling, TransactionType, PaymentStatus, SalaryStatus
from app.models.medical import MedicalRecord, MedicalDocument

logger = logging.getLogger(__name__)


def init_database():
    """
    Initialize the database schema.
    Creates all tables defined in the models.
    """
    try:
        logger.info("Initializing database schema...")
        db.create_all()
        logger.info("Database schema initialized successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to initialize database schema: {str(e)}")
        return False


def create_admin_user(username="admin", email="admin@hospital.com", password="admin123"):
    """
    Create the initial admin user if it doesn't exist.
    
    Args:
        username (str): Admin username
        email (str): Admin email
        password (str): Admin password
        
    Returns:
        tuple: (success: bool, user: User or None, message: str)
    """
    try:
        # Check if admin user already exists
        existing_admin = User.query.filter_by(role=UserRole.ADMIN).first()
        if existing_admin:
            logger.info(f"Admin user already exists: {existing_admin.username}")
            return True, existing_admin, "Admin user already exists"
        
        # Check if username or email already exists
        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()
        
        if existing_user:
            logger.warning(f"User with username '{username}' or email '{email}' already exists")
            return False, None, "Username or email already exists"
        
        # Create admin user
        admin_user = User(
            username=username,
            email=email,
            role=UserRole.ADMIN,
            is_active=True
        )
        admin_user.set_password(password)
        
        db.session.add(admin_user)
        db.session.commit()
        
        logger.info(f"Admin user created successfully: {username}")
        return True, admin_user, "Admin user created successfully"
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to create admin user: {str(e)}")
        return False, None, f"Failed to create admin user: {str(e)}"


def seed_sample_data():
    """
    Seed the database with sample data for development and testing.
    
    Returns:
        bool: True if seeding was successful, False otherwise
    """
    try:
        logger.info("Starting database seeding with sample data...")
        
        # Check if data already exists
        if User.query.count() > 1:  # More than just the admin user
            logger.info("Sample data already exists, skipping seeding")
            return True
        
        # Create sample users
        users_created = _create_sample_users()
        if not users_created:
            return False
        
        # Create sample appointments
        appointments_created = _create_sample_appointments()
        if not appointments_created:
            return False
        
        # Create sample financial records
        financial_created = _create_sample_financial_records()
        if not financial_created:
            return False
        
        # Create sample medical records
        medical_created = _create_sample_medical_records()
        if not medical_created:
            return False
        
        db.session.commit()
        logger.info("Sample data seeding completed successfully")
        return True
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Failed to seed sample data: {str(e)}")
        return False


def _create_sample_users():
    """Create sample users for different roles."""
    try:
        # Sample doctors
        doctors_data = [
            {
                'username': 'dr_smith',
                'email': 'dr.smith@hospital.com',
                'password': 'doctor123',
                'specialization': 'Cardiology',
                'license_number': 'MD001',
                'phone': '+1-555-0101',
                'consultation_fee': Decimal('150.00'),
                'available_hours': {
                    'monday': ['09:00', '17:00'],
                    'tuesday': ['09:00', '17:00'],
                    'wednesday': ['09:00', '17:00'],
                    'thursday': ['09:00', '17:00'],
                    'friday': ['09:00', '15:00']
                }
            },
            {
                'username': 'dr_johnson',
                'email': 'dr.johnson@hospital.com',
                'password': 'doctor123',
                'specialization': 'Pediatrics',
                'license_number': 'MD002',
                'phone': '+1-555-0102',
                'consultation_fee': Decimal('120.00'),
                'available_hours': {
                    'monday': ['08:00', '16:00'],
                    'tuesday': ['08:00', '16:00'],
                    'wednesday': ['08:00', '16:00'],
                    'thursday': ['08:00', '16:00'],
                    'friday': ['08:00', '14:00']
                }
            },
            {
                'username': 'dr_williams',
                'email': 'dr.williams@hospital.com',
                'password': 'doctor123',
                'specialization': 'Orthopedics',
                'license_number': 'MD003',
                'phone': '+1-555-0103',
                'consultation_fee': Decimal('180.00'),
                'available_hours': {
                    'monday': ['10:00', '18:00'],
                    'tuesday': ['10:00', '18:00'],
                    'wednesday': ['10:00', '18:00'],
                    'thursday': ['10:00', '18:00'],
                    'friday': ['10:00', '16:00']
                }
            }
        ]
        
        for doctor_data in doctors_data:
            # Create user
            user = User(
                username=doctor_data['username'],
                email=doctor_data['email'],
                role=UserRole.DOCTOR,
                is_active=True
            )
            user.set_password(doctor_data['password'])
            db.session.add(user)
            db.session.flush()  # Get the user ID
            
            # Create doctor profile
            doctor = Doctor(
                id=user.id,
                specialization=doctor_data['specialization'],
                license_number=doctor_data['license_number'],
                phone=doctor_data['phone'],
                consultation_fee=doctor_data['consultation_fee'],
                available_hours=doctor_data['available_hours']
            )
            db.session.add(doctor)
        
        # Sample patients
        patients_data = [
            {
                'username': 'john_doe',
                'email': 'john.doe@email.com',
                'password': 'patient123',
                'date_of_birth': date(1985, 3, 15),
                'gender': 'Male',
                'phone': '+1-555-0201',
                'address': '123 Main St, City, State 12345',
                'emergency_contact': 'Jane Doe - +1-555-0202',
                'medical_history': 'No known allergies. Previous surgery: Appendectomy (2010)'
            },
            {
                'username': 'jane_smith',
                'email': 'jane.smith@email.com',
                'password': 'patient123',
                'date_of_birth': date(1990, 7, 22),
                'gender': 'Female',
                'phone': '+1-555-0203',
                'address': '456 Oak Ave, City, State 12345',
                'emergency_contact': 'John Smith - +1-555-0204',
                'medical_history': 'Allergic to penicillin. Diabetes Type 2 (diagnosed 2020)'
            },
            {
                'username': 'bob_wilson',
                'email': 'bob.wilson@email.com',
                'password': 'patient123',
                'date_of_birth': date(1978, 11, 8),
                'gender': 'Male',
                'phone': '+1-555-0205',
                'address': '789 Pine St, City, State 12345',
                'emergency_contact': 'Mary Wilson - +1-555-0206',
                'medical_history': 'Hypertension. Regular medication: Lisinopril 10mg daily'
            },
            {
                'username': 'alice_brown',
                'email': 'alice.brown@email.com',
                'password': 'patient123',
                'date_of_birth': date(1995, 2, 14),
                'gender': 'Female',
                'phone': '+1-555-0207',
                'address': '321 Elm St, City, State 12345',
                'emergency_contact': 'Tom Brown - +1-555-0208',
                'medical_history': 'No significant medical history'
            }
        ]
        
        for patient_data in patients_data:
            # Create user
            user = User(
                username=patient_data['username'],
                email=patient_data['email'],
                role=UserRole.PATIENT,
                is_active=True
            )
            user.set_password(patient_data['password'])
            db.session.add(user)
            db.session.flush()  # Get the user ID
            
            # Create patient profile
            patient = Patient(
                id=user.id,
                date_of_birth=patient_data['date_of_birth'],
                gender=patient_data['gender'],
                phone=patient_data['phone'],
                address=patient_data['address'],
                emergency_contact=patient_data['emergency_contact'],
                medical_history=patient_data['medical_history']
            )
            db.session.add(patient)
        
        # Sample reception manager
        reception_user = User(
            username='reception_manager',
            email='reception@hospital.com',
            role=UserRole.RECEPTION_MANAGER,
            is_active=True
        )
        reception_user.set_password('reception123')
        db.session.add(reception_user)
        
        logger.info("Sample users created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to create sample users: {str(e)}")
        return False


def _create_sample_appointments():
    """Create sample appointments."""
    try:
        # Get created users
        doctors = Doctor.query.all()
        patients = Patient.query.all()
        admin_user = User.query.filter_by(role=UserRole.ADMIN).first()
        
        if not doctors or not patients or not admin_user:
            logger.error("Required users not found for creating appointments")
            return False
        
        # Sample appointments
        base_date = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
        
        appointments_data = [
            {
                'patient': patients[0],
                'doctor': doctors[0],
                'date': base_date + timedelta(days=1),
                'status': AppointmentStatus.SCHEDULED,
                'fee': doctors[0].consultation_fee,
                'notes': 'Regular checkup appointment'
            },
            {
                'patient': patients[1],
                'doctor': doctors[1],
                'date': base_date + timedelta(days=2, hours=2),
                'status': AppointmentStatus.SCHEDULED,
                'fee': doctors[1].consultation_fee,
                'notes': 'Follow-up for diabetes management'
            },
            {
                'patient': patients[2],
                'doctor': doctors[0],
                'date': base_date - timedelta(days=5),
                'status': AppointmentStatus.COMPLETED,
                'fee': doctors[0].consultation_fee,
                'notes': 'Hypertension consultation - completed'
            },
            {
                'patient': patients[3],
                'doctor': doctors[2],
                'date': base_date + timedelta(days=3, hours=3),
                'status': AppointmentStatus.SCHEDULED,
                'fee': doctors[2].consultation_fee,
                'notes': 'Orthopedic consultation for knee pain'
            },
            {
                'patient': patients[0],
                'doctor': doctors[1],
                'date': base_date - timedelta(days=10),
                'status': AppointmentStatus.CANCELLED,
                'fee': doctors[1].consultation_fee,
                'notes': 'Cancelled by patient'
            }
        ]
        
        for apt_data in appointments_data:
            appointment = Appointment(
                patient_id=apt_data['patient'].id,
                doctor_id=apt_data['doctor'].id,
                appointment_date=apt_data['date'],
                duration=30,
                status=apt_data['status'],
                fee_amount=apt_data['fee'],
                notes=apt_data['notes'],
                created_by=admin_user.id
            )
            db.session.add(appointment)
        
        logger.info("Sample appointments created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to create sample appointments: {str(e)}")
        return False


def _create_sample_financial_records():
    """Create sample financial records."""
    try:
        # Get required data
        appointments = Appointment.query.all()
        patients = Patient.query.all()
        doctors = Doctor.query.all()
        admin_user = User.query.filter_by(role=UserRole.ADMIN).first()
        
        if not appointments or not admin_user:
            logger.error("Required data not found for creating financial records")
            return False
        
        # Create patient billing records for appointments
        for appointment in appointments:
            billing = PatientBilling(
                patient_id=appointment.patient_id,
                appointment_id=appointment.id,
                total_amount=appointment.fee_amount,
                paid_amount=appointment.fee_amount if appointment.status == AppointmentStatus.COMPLETED else Decimal('0.00'),
                outstanding_balance=Decimal('0.00') if appointment.status == AppointmentStatus.COMPLETED else appointment.fee_amount,
                payment_status=PaymentStatus.PAID if appointment.status == AppointmentStatus.COMPLETED else PaymentStatus.PENDING,
                billing_date=appointment.created_at,
                due_date=appointment.appointment_date + timedelta(days=30)
            )
            db.session.add(billing)
        
        # Create sample transactions
        transactions_data = [
            {
                'type': TransactionType.INCOME,
                'category': 'Consultation Fees',
                'amount': Decimal('450.00'),
                'description': 'Patient consultation fees for the week',
                'date': datetime.now() - timedelta(days=7)
            },
            {
                'type': TransactionType.EXPENSE,
                'category': 'Medical Supplies',
                'amount': Decimal('1200.00'),
                'description': 'Monthly medical supplies purchase',
                'date': datetime.now() - timedelta(days=15)
            },
            {
                'type': TransactionType.EXPENSE,
                'category': 'Equipment Maintenance',
                'amount': Decimal('800.00'),
                'description': 'X-ray machine maintenance',
                'date': datetime.now() - timedelta(days=20)
            },
            {
                'type': TransactionType.INCOME,
                'category': 'Insurance Payments',
                'amount': Decimal('2500.00'),
                'description': 'Insurance reimbursements',
                'date': datetime.now() - timedelta(days=10)
            }
        ]
        
        for trans_data in transactions_data:
            transaction = Transaction(
                transaction_type=trans_data['type'],
                category=trans_data['category'],
                amount=trans_data['amount'],
                description=trans_data['description'],
                processed_by=admin_user.id,
                transaction_date=trans_data['date']
            )
            db.session.add(transaction)
        
        # Create sample salary records
        current_month = datetime.now().strftime('%Y-%m')
        
        for doctor in doctors:
            salary = Salary(
                employee_id=doctor.user.id,  # Use user.id instead of doctor.id
                base_salary=Decimal('8000.00'),
                bonus=Decimal('500.00'),
                deductions=Decimal('200.00'),
                net_salary=Decimal('8300.00'),
                pay_period=current_month,
                payment_date=datetime.now() - timedelta(days=5),
                status=SalaryStatus.PAID
            )
            db.session.add(salary)
        
        # Reception manager salary
        reception_user = User.query.filter_by(role=UserRole.RECEPTION_MANAGER).first()
        if reception_user:
            salary = Salary(
                employee_id=reception_user.id,
                base_salary=Decimal('4000.00'),
                bonus=Decimal('200.00'),
                deductions=Decimal('100.00'),
                net_salary=Decimal('4100.00'),
                pay_period=current_month,
                payment_date=datetime.now() - timedelta(days=5),
                status=SalaryStatus.PAID
            )
            db.session.add(salary)
        
        logger.info("Sample financial records created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to create sample financial records: {str(e)}")
        return False


def _create_sample_medical_records():
    """Create sample medical records."""
    try:
        # Get completed appointments
        completed_appointments = Appointment.query.filter_by(status=AppointmentStatus.COMPLETED).all()
        
        if not completed_appointments:
            logger.info("No completed appointments found, skipping medical records")
            return True
        
        # Create medical records for completed appointments
        for appointment in completed_appointments:
            medical_record = MedicalRecord(
                patient_id=appointment.patient_id,
                doctor_id=appointment.doctor_id,
                appointment_id=appointment.id,
                diagnosis='Routine examination completed. Patient in good health.',
                treatment='Advised regular exercise and balanced diet.',
                prescription='Multivitamin tablets - 1 daily for 30 days',
                notes='Patient responded well to consultation. No immediate concerns.',
                follow_up_required=True,
                follow_up_notes='Schedule follow-up in 6 months for routine checkup',
                follow_up_date=appointment.appointment_date.date() + timedelta(days=180),
                record_date=appointment.appointment_date
            )
            db.session.add(medical_record)
        
        logger.info("Sample medical records created successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to create sample medical records: {str(e)}")
        return False


def reset_database():
    """
    Reset the database by dropping all tables and recreating them.
    WARNING: This will delete all data!
    
    Returns:
        bool: True if reset was successful, False otherwise
    """
    try:
        logger.warning("Resetting database - all data will be lost!")
        db.drop_all()
        db.create_all()
        logger.info("Database reset completed successfully")
        return True
    except Exception as e:
        logger.error(f"Failed to reset database: {str(e)}")
        return False


def get_database_info():
    """
    Get information about the current database state.
    
    Returns:
        dict: Database information including table counts
    """
    try:
        info = {
            'users': User.query.count(),
            'doctors': Doctor.query.count(),
            'patients': Patient.query.count(),
            'appointments': Appointment.query.count(),
            'transactions': Transaction.query.count(),
            'salaries': Salary.query.count(),
            'patient_billing': PatientBilling.query.count(),
            'medical_records': MedicalRecord.query.count(),
            'medical_documents': MedicalDocument.query.count(),
            'admin_users': User.query.filter_by(role=UserRole.ADMIN).count()
        }
        return info
    except Exception as e:
        logger.error(f"Failed to get database info: {str(e)}")
        return {}


def check_database_health():
    """
    Check the health of the database and return status information.
    
    Returns:
        dict: Health check results
    """
    try:
        # Test basic database connectivity
        db.session.execute('SELECT 1')
        
        # Check for admin user
        admin_exists = User.query.filter_by(role=UserRole.ADMIN).first() is not None
        
        # Get table counts
        info = get_database_info()
        
        health_status = {
            'database_connected': True,
            'admin_user_exists': admin_exists,
            'tables_info': info,
            'status': 'healthy' if admin_exists else 'needs_admin_user'
        }
        
        return health_status
        
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        return {
            'database_connected': False,
            'admin_user_exists': False,
            'tables_info': {},
            'status': 'unhealthy',
            'error': str(e)
        }