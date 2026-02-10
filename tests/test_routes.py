"""
Route Integration Tests

This module contains integration tests for all API endpoints
and form submissions in the Hospital Management System.
"""

import pytest
from datetime import datetime, date
from decimal import Decimal
from flask import url_for
from app.models.user import User, UserRole
from app.models.appointment import Appointment, AppointmentStatus
from app.models.financial import PatientBilling, PaymentStatus


class TestAuthRoutes:
    """Test cases for authentication routes."""
    
    def test_login_page(self, client):
        """Test login page access."""
        response = client.get('/auth/login')
        assert response.status_code == 200
        assert b'Login' in response.data
    
    def test_login_success(self, client, admin_user):
        """Test successful login."""
        response = client.post('/auth/login', data={
            'username': 'admin_test',
            'password': 'admin123',
            'remember_me': False
        }, follow_redirects=True)
        
        assert response.status_code == 200
        # Should redirect to dashboard after login
    
    def test_login_invalid_credentials(self, client, admin_user):
        """Test login with invalid credentials."""
        response = client.post('/auth/login', data={
            'username': 'admin_test',
            'password': 'wrongpassword'
        })
        
        assert response.status_code == 200
        assert b'Invalid username or password' in response.data
    
    def test_logout(self, authenticated_client):
        """Test logout functionality."""
        response = authenticated_client.get('/auth/logout', follow_redirects=True)
        assert response.status_code == 200
    
    def test_register_page(self, client):
        """Test registration page access."""
        response = client.get('/auth/register')
        assert response.status_code == 200
        assert b'Register' in response.data
    
    def test_register_new_user(self, client, db_session):
        """Test new user registration."""
        response = client.post('/auth/register', data={
            'username': 'newuser',
            'email': 'newuser@test.com',
            'password': 'password123',
            'password2': 'password123',
            'role': 'PATIENT'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify user was created
        user = User.query.filter_by(username='newuser').first()
        assert user is not None
        assert user.email == 'newuser@test.com'
        assert user.role == UserRole.PATIENT


class TestMainRoutes:
    """Test cases for main application routes."""
    
    def test_index_page(self, client):
        """Test index page access."""
        response = client.get('/')
        assert response.status_code == 200
    
    def test_dashboard_requires_auth(self, client):
        """Test dashboard requires authentication."""
        response = client.get('/dashboard')
        assert response.status_code == 302  # Redirect to login
    
    def test_dashboard_authenticated(self, authenticated_client):
        """Test dashboard with authentication."""
        response = authenticated_client.get('/dashboard', follow_redirects=True)
        assert response.status_code == 200
        assert b'Dashboard' in response.data


class TestAdminRoutes:
    """Test cases for admin routes."""
    
    def test_admin_dashboard_requires_admin(self, client, doctor_user):
        """Test admin dashboard requires admin role."""
        with client.session_transaction() as sess:
            sess['_user_id'] = str(doctor_user.id)
            sess['_fresh'] = True
        
        response = client.get('/admin/dashboard')
        assert response.status_code == 403  # Forbidden
    
    def test_admin_dashboard_success(self, authenticated_client):
        """Test admin dashboard access with admin user."""
        response = authenticated_client.get('/admin/dashboard')
        assert response.status_code == 200
        assert b'Admin Dashboard' in response.data
    
    def test_admin_users_list(self, authenticated_client):
        """Test admin users list page."""
        response = authenticated_client.get('/admin/users')
        assert response.status_code == 200
        assert b'Users' in response.data
    
    def test_create_user_page(self, authenticated_client):
        """Test create user page."""
        response = authenticated_client.get('/admin/create_user')
        assert response.status_code == 200
        assert b'Create User' in response.data
    
    def test_create_user_post(self, authenticated_client, db_session):
        """Test creating a new user via admin."""
        response = authenticated_client.post('/admin/create_user', data={
            'username': 'newdoctor',
            'email': 'newdoctor@test.com',
            'password': 'password123',
            'password2': 'password123',
            'role': 'DOCTOR',
            'is_active': True
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify user was created
        user = User.query.filter_by(username='newdoctor').first()
        assert user is not None
        assert user.role == UserRole.DOCTOR


class TestDoctorRoutes:
    """Test cases for doctor routes."""
    
    def test_doctor_dashboard_requires_doctor(self, client, patient_user):
        """Test doctor dashboard requires doctor role."""
        with client.session_transaction() as sess:
            sess['_user_id'] = str(patient_user.id)
            sess['_fresh'] = True
        
        response = client.get('/doctor/dashboard')
        assert response.status_code == 403  # Forbidden
    
    def test_doctor_dashboard_success(self, doctor_authenticated_client):
        """Test doctor dashboard access."""
        response = doctor_authenticated_client.get('/doctor/dashboard')
        assert response.status_code == 200
        assert b'Doctor Dashboard' in response.data
    
    def test_doctor_appointments(self, doctor_authenticated_client):
        """Test doctor appointments page."""
        response = doctor_authenticated_client.get('/doctor/appointments')
        assert response.status_code == 200
        assert b'Appointments' in response.data
    
    def test_doctor_patients(self, doctor_authenticated_client):
        """Test doctor patients page."""
        response = doctor_authenticated_client.get('/doctor/patients')
        assert response.status_code == 200
        assert b'Patients' in response.data


class TestPatientRoutes:
    """Test cases for patient routes."""
    
    def test_patient_dashboard_requires_patient(self, client, doctor_user):
        """Test patient dashboard requires patient role."""
        with client.session_transaction() as sess:
            sess['_user_id'] = str(doctor_user.id)
            sess['_fresh'] = True
        
        response = client.get('/patient/dashboard')
        assert response.status_code == 403  # Forbidden
    
    def test_patient_dashboard_success(self, patient_authenticated_client):
        """Test patient dashboard access."""
        response = patient_authenticated_client.get('/patient/dashboard')
        assert response.status_code == 200
        assert b'Patient Dashboard' in response.data
    
    def test_patient_appointments(self, patient_authenticated_client):
        """Test patient appointments page."""
        response = patient_authenticated_client.get('/patient/appointments')
        assert response.status_code == 200
        assert b'My Appointments' in response.data
    
    def test_patient_medical_history(self, patient_authenticated_client):
        """Test patient medical history page."""
        response = patient_authenticated_client.get('/patient/medical_history')
        assert response.status_code == 200
        assert b'Medical History' in response.data


class TestReceptionRoutes:
    """Test cases for reception routes."""
    
    def test_reception_dashboard_requires_reception(self, client, patient_user):
        """Test reception dashboard requires reception role."""
        with client.session_transaction() as sess:
            sess['_user_id'] = str(patient_user.id)
            sess['_fresh'] = True
        
        response = client.get('/reception/dashboard')
        assert response.status_code == 403  # Forbidden
    
    def test_reception_dashboard_success(self, reception_authenticated_client):
        """Test reception dashboard access."""
        response = reception_authenticated_client.get('/reception/dashboard')
        assert response.status_code == 200
        assert b'Reception Dashboard' in response.data
    
    def test_reception_appointments(self, reception_authenticated_client):
        """Test reception appointments page."""
        response = reception_authenticated_client.get('/reception/appointments')
        assert response.status_code == 200
        assert b'Appointments' in response.data
    
    def test_reception_patients(self, reception_authenticated_client):
        """Test reception patients page."""
        response = reception_authenticated_client.get('/reception/patients')
        assert response.status_code == 200
        assert b'Patients' in response.data


class TestAppointmentRoutes:
    """Test cases for appointment routes."""
    
    def test_book_appointment_page(self, patient_authenticated_client):
        """Test appointment booking page."""
        response = patient_authenticated_client.get('/appointment/book')
        assert response.status_code == 200
        assert b'Book Appointment' in response.data
    
    def test_book_appointment_post(self, patient_authenticated_client, doctor_user, patient_user, db_session):
        """Test booking an appointment."""
        response = patient_authenticated_client.post('/appointment/book', data={
            'doctor_id': doctor_user.id,
            'appointment_date': '2024-07-15',
            'appointment_time': '10:00',
            'notes': 'Regular checkup'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify appointment was created
        appointment = Appointment.query.filter_by(
            patient_id=patient_user.id,
            doctor_id=doctor_user.id
        ).first()
        assert appointment is not None
        assert appointment.notes == 'Regular checkup'
    
    def test_view_appointment(self, patient_authenticated_client, sample_appointment):
        """Test viewing an appointment."""
        response = patient_authenticated_client.get(f'/appointment/view/{sample_appointment.id}')
        assert response.status_code == 200
        assert b'Appointment Details' in response.data
    
    def test_cancel_appointment(self, patient_authenticated_client, sample_appointment, db_session):
        """Test cancelling an appointment."""
        response = patient_authenticated_client.post(
            f'/appointment/cancel/{sample_appointment.id}',
            follow_redirects=True
        )
        
        assert response.status_code == 200
        
        # Verify appointment was cancelled
        db_session.refresh(sample_appointment)
        assert sample_appointment.status == AppointmentStatus.CANCELLED


class TestFinancialRoutes:
    """Test cases for financial routes."""
    
    def test_financial_dashboard_requires_staff(self, client, patient_user):
        """Test financial dashboard requires staff role."""
        with client.session_transaction() as sess:
            sess['_user_id'] = str(patient_user.id)
            sess['_fresh'] = True
        
        response = client.get('/financial/dashboard')
        assert response.status_code == 403  # Forbidden
    
    def test_financial_dashboard_success(self, authenticated_client):
        """Test financial dashboard access."""
        response = authenticated_client.get('/financial/dashboard')
        assert response.status_code == 200
        assert b'Financial Dashboard' in response.data
    
    def test_billing_list(self, reception_authenticated_client):
        """Test billing list page."""
        response = reception_authenticated_client.get('/financial/billing')
        assert response.status_code == 200
        assert b'Patient Billing' in response.data
    
    def test_process_payment_page(self, reception_authenticated_client, sample_billing):
        """Test payment processing page."""
        response = reception_authenticated_client.get(f'/financial/process_payment/{sample_billing.id}')
        assert response.status_code == 200
        assert b'Process Payment' in response.data
    
    def test_process_payment_post(self, reception_authenticated_client, sample_billing, db_session):
        """Test processing a payment."""
        response = reception_authenticated_client.post(f'/financial/process_payment/{sample_billing.id}', data={
            'payment_amount': '50.00',
            'payment_method': 'CASH',
            'notes': 'Partial payment'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify payment was processed
        db_session.refresh(sample_billing)
        assert sample_billing.paid_amount == Decimal('50.00')
        assert sample_billing.payment_status == PaymentStatus.PARTIAL


class TestErrorHandling:
    """Test cases for error handling."""
    
    def test_404_error(self, client):
        """Test 404 error handling."""
        response = client.get('/nonexistent-page')
        assert response.status_code == 404
    
    def test_403_error(self, client, patient_user):
        """Test 403 error handling."""
        with client.session_transaction() as sess:
            sess['_user_id'] = str(patient_user.id)
            sess['_fresh'] = True
        
        response = client.get('/admin/dashboard')
        assert response.status_code == 403
    
    def test_unauthorized_access(self, client):
        """Test unauthorized access to protected routes."""
        response = client.get('/admin/dashboard')
        assert response.status_code == 302  # Redirect to login


class TestFormValidation:
    """Test cases for form validation."""
    
    def test_login_form_validation(self, client):
        """Test login form validation."""
        # Test empty form
        response = client.post('/auth/login', data={})
        assert response.status_code == 200
        assert b'This field is required' in response.data
        
        # Test invalid username
        response = client.post('/auth/login', data={
            'username': '',
            'password': 'password123'
        })
        assert response.status_code == 200
        assert b'This field is required' in response.data
    
    def test_registration_form_validation(self, client):
        """Test registration form validation."""
        # Test password mismatch
        response = client.post('/auth/register', data={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'password123',
            'password2': 'differentpassword',
            'role': 'PATIENT'
        })
        assert response.status_code == 200
        assert b'Field must be equal to password' in response.data
        
        # Test invalid email
        response = client.post('/auth/register', data={
            'username': 'testuser',
            'email': 'invalid-email',
            'password': 'password123',
            'password2': 'password123',
            'role': 'PATIENT'
        })
        assert response.status_code == 200
        assert b'Invalid email address' in response.data
    
    def test_appointment_form_validation(self, patient_authenticated_client):
        """Test appointment booking form validation."""
        # Test empty form
        response = patient_authenticated_client.post('/appointment/book', data={})
        assert response.status_code == 200
        assert b'This field is required' in response.data
        
        # Test past date
        response = patient_authenticated_client.post('/appointment/book', data={
            'doctor_id': '1',
            'appointment_date': '2020-01-01',
            'appointment_time': '10:00',
            'notes': 'Test appointment'
        })
        assert response.status_code == 200
        # Should show validation error for past date


class TestDatabaseIntegration:
    """Test cases for database integration."""
    
    def test_user_creation_and_retrieval(self, db_session):
        """Test user creation and database retrieval."""
        user = User(
            username='dbtest',
            email='dbtest@example.com',
            role=UserRole.PATIENT
        )
        user.set_password('password123')
        
        db_session.add(user)
        db_session.commit()
        
        # Retrieve user from database
        retrieved_user = User.query.filter_by(username='dbtest').first()
        assert retrieved_user is not None
        assert retrieved_user.email == 'dbtest@example.com'
        assert retrieved_user.check_password('password123') is True
    
    def test_appointment_creation_with_relationships(self, db_session, doctor_user, patient_user, admin_user):
        """Test appointment creation with proper relationships."""
        appointment = Appointment(
            patient_id=patient_user.id,
            doctor_id=doctor_user.id,
            appointment_date=datetime(2024, 8, 15, 14, 0),
            duration=45,
            status=AppointmentStatus.SCHEDULED,
            fee_amount=Decimal('200.00'),
            notes='Follow-up appointment',
            created_by=admin_user.id
        )
        
        db_session.add(appointment)
        db_session.commit()
        
        # Test relationships
        assert appointment.patient.user == patient_user
        assert appointment.doctor.user == doctor_user
        assert appointment.created_by_user == admin_user
    
    def test_transaction_rollback(self, db_session):
        """Test database transaction rollback."""
        initial_count = User.query.count()
        
        try:
            # Create user with duplicate username (should fail)
            user1 = User(username='duplicate', email='user1@test.com', role=UserRole.PATIENT)
            user2 = User(username='duplicate', email='user2@test.com', role=UserRole.PATIENT)
            
            db_session.add(user1)
            db_session.add(user2)
            db_session.commit()
        except Exception:
            db_session.rollback()
        
        # Count should remain the same
        final_count = User.query.count()
        assert final_count == initial_count