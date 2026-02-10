"""
Authentication and Authorization Tests

This module contains tests for authentication flows and
authorization mechanisms in the Hospital Management System.
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import patch, Mock
from flask import url_for
from flask_login import current_user
from app.models.user import User, UserRole
from app.utils.decorators import role_required, roles_required, resource_owner_required


class TestAuthentication:
    """Test cases for authentication functionality."""
    
    def test_user_login_success(self, client, admin_user):
        """Test successful user login."""
        response = client.post('/auth/login', data={
            'username': 'admin_test',
            'password': 'admin123'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        # User should be redirected to dashboard after successful login
    
    def test_user_login_failure(self, client, admin_user):
        """Test failed user login with wrong credentials."""
        response = client.post('/auth/login', data={
            'username': 'admin_test',
            'password': 'wrongpassword'
        })
        
        assert response.status_code == 200
        assert b'Invalid username or password' in response.data
    
    def test_user_login_inactive_account(self, client, db_session):
        """Test login with inactive account."""
        # Create inactive user
        user = User(
            username='inactive_user',
            email='inactive@test.com',
            role=UserRole.PATIENT,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        response = client.post('/auth/login', data={
            'username': 'inactive_user',
            'password': 'password123'
        })
        
        assert response.status_code == 200
        assert b'Account is inactive' in response.data
    
    def test_user_logout(self, authenticated_client):
        """Test user logout."""
        response = authenticated_client.get('/auth/logout', follow_redirects=True)
        assert response.status_code == 200
        # Should redirect to login page or home page
    
    def test_remember_me_functionality(self, client, admin_user):
        """Test remember me functionality."""
        response = client.post('/auth/login', data={
            'username': 'admin_test',
            'password': 'admin123',
            'remember_me': True
        }, follow_redirects=True)
        
        assert response.status_code == 200
        # Should set remember me cookie
    
    def test_password_reset_request(self, client, admin_user):
        """Test password reset request."""
        response = client.post('/auth/reset_password_request', data={
            'email': 'admin@test.com'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        # Should generate reset token
        assert admin_user.reset_token is not None
    
    def test_password_reset_with_valid_token(self, client, admin_user, db_session):
        """Test password reset with valid token."""
        token = admin_user.generate_reset_token()
        db_session.commit()
        
        response = client.post(f'/auth/reset_password/{token}', data={
            'password': 'newpassword123',
            'password2': 'newpassword123'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        
        # Verify password was changed
        db_session.refresh(admin_user)
        assert admin_user.check_password('newpassword123') is True
        assert admin_user.reset_token is None
    
    def test_password_reset_with_invalid_token(self, client):
        """Test password reset with invalid token."""
        response = client.get('/auth/reset_password/invalid_token')
        assert response.status_code == 302  # Should redirect
    
    def test_password_reset_with_expired_token(self, client, admin_user, db_session):
        """Test password reset with expired token."""
        token = admin_user.generate_reset_token()
        # Manually expire the token
        admin_user.reset_token_expiry = datetime.utcnow() - timedelta(hours=2)
        db_session.commit()
        
        response = client.get(f'/auth/reset_password/{token}')
        assert response.status_code == 302  # Should redirect


class TestAuthorization:
    """Test cases for authorization and access control."""
    
    def test_admin_only_route_access(self, client, admin_user, doctor_user):
        """Test admin-only route access control."""
        # Test admin access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(admin_user.id)
            sess['_fresh'] = True
        
        response = client.get('/admin/dashboard')
        assert response.status_code == 200
        
        # Test non-admin access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(doctor_user.id)
            sess['_fresh'] = True
        
        response = client.get('/admin/dashboard')
        assert response.status_code == 403
    
    def test_doctor_only_route_access(self, client, doctor_user, patient_user):
        """Test doctor-only route access control."""
        # Test doctor access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(doctor_user.id)
            sess['_fresh'] = True
        
        response = client.get('/doctor/dashboard')
        assert response.status_code == 200
        
        # Test non-doctor access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(patient_user.id)
            sess['_fresh'] = True
        
        response = client.get('/doctor/dashboard')
        assert response.status_code == 403
    
    def test_patient_only_route_access(self, client, patient_user, doctor_user):
        """Test patient-only route access control."""
        # Test patient access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(patient_user.id)
            sess['_fresh'] = True
        
        response = client.get('/patient/dashboard')
        assert response.status_code == 200
        
        # Test non-patient access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(doctor_user.id)
            sess['_fresh'] = True
        
        response = client.get('/patient/dashboard')
        assert response.status_code == 403
    
    def test_staff_only_route_access(self, client, admin_user, doctor_user, reception_user, patient_user):
        """Test staff-only route access control."""
        # Test admin access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(admin_user.id)
            sess['_fresh'] = True
        
        response = client.get('/financial/dashboard')
        assert response.status_code == 200
        
        # Test doctor access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(doctor_user.id)
            sess['_fresh'] = True
        
        response = client.get('/financial/dashboard')
        assert response.status_code == 200
        
        # Test reception access
        with client.session_transaction() as sess:
            sess['_user_id'] = str(reception_user.id)
            sess['_fresh'] = True
        
        response = client.get('/financial/dashboard')
        assert response.status_code == 200
        
        # Test patient access (should be denied)
        with client.session_transaction() as sess:
            sess['_user_id'] = str(patient_user.id)
            sess['_fresh'] = True
        
        response = client.get('/financial/dashboard')
        assert response.status_code == 403
    
    def test_unauthenticated_access(self, client):
        """Test unauthenticated access to protected routes."""
        protected_routes = [
            '/dashboard',
            '/admin/dashboard',
            '/doctor/dashboard',
            '/patient/dashboard',
            '/reception/dashboard',
            '/financial/dashboard'
        ]
        
        for route in protected_routes:
            response = client.get(route)
            assert response.status_code == 302  # Should redirect to login
    
    def test_inactive_user_access(self, client, db_session):
        """Test access with inactive user account."""
        # Create inactive user
        user = User(
            username='inactive_test',
            email='inactive@test.com',
            role=UserRole.ADMIN,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        with client.session_transaction() as sess:
            sess['_user_id'] = str(user.id)
            sess['_fresh'] = True
        
        response = client.get('/admin/dashboard')
        assert response.status_code == 403  # Should be forbidden


class TestRoleDecorators:
    """Test cases for role-based decorators."""
    
    def test_role_required_decorator(self, app_context):
        """Test role_required decorator functionality."""
        @role_required(UserRole.ADMIN)
        def admin_only_function():
            return "Admin access granted"
        
        # Mock current_user as admin
        with patch('app.utils.decorators.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.is_active = True
            mock_user.role = UserRole.ADMIN
            
            result = admin_only_function()
            assert result == "Admin access granted"
        
        # Mock current_user as non-admin
        with patch('app.utils.decorators.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.is_active = True
            mock_user.role = UserRole.DOCTOR
            
            with pytest.raises(Exception):  # Should raise 403 abort
                admin_only_function()
    
    def test_roles_required_decorator(self, app_context):
        """Test roles_required decorator functionality."""
        @roles_required(UserRole.ADMIN, UserRole.DOCTOR)
        def staff_function():
            return "Staff access granted"
        
        # Test admin access
        with patch('app.utils.decorators.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.is_active = True
            mock_user.role = UserRole.ADMIN
            
            result = staff_function()
            assert result == "Staff access granted"
        
        # Test doctor access
        with patch('app.utils.decorators.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.is_active = True
            mock_user.role = UserRole.DOCTOR
            
            result = staff_function()
            assert result == "Staff access granted"
        
        # Test patient access (should fail)
        with patch('app.utils.decorators.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.is_active = True
            mock_user.role = UserRole.PATIENT
            
            with pytest.raises(Exception):  # Should raise 403 abort
                staff_function()
    
    def test_resource_owner_required_decorator(self, app_context):
        """Test resource_owner_required decorator functionality."""
        @resource_owner_required('user_id')
        def user_resource_function(user_id):
            return f"Access granted for user {user_id}"
        
        # Test owner access
        with patch('app.utils.decorators.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.is_active = True
            mock_user.role = UserRole.PATIENT
            mock_user.id = 123
            
            result = user_resource_function(user_id=123)
            assert result == "Access granted for user 123"
        
        # Test admin access (should be allowed)
        with patch('app.utils.decorators.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.is_active = True
            mock_user.role = UserRole.ADMIN
            mock_user.id = 1
            
            result = user_resource_function(user_id=123)
            assert result == "Access granted for user 123"
        
        # Test non-owner access (should fail)
        with patch('app.utils.decorators.current_user') as mock_user:
            mock_user.is_authenticated = True
            mock_user.is_active = True
            mock_user.role = UserRole.PATIENT
            mock_user.id = 456
            
            with pytest.raises(Exception):  # Should raise 403 abort
                user_resource_function(user_id=123)


class TestSessionManagement:
    """Test cases for session management."""
    
    def test_session_creation_on_login(self, client, admin_user):
        """Test session creation on successful login."""
        response = client.post('/auth/login', data={
            'username': 'admin_test',
            'password': 'admin123'
        })
        
        # Check if session was created
        with client.session_transaction() as sess:
            assert '_user_id' in sess
            assert sess['_user_id'] == str(admin_user.id)
    
    def test_session_destruction_on_logout(self, authenticated_client):
        """Test session destruction on logout."""
        # Verify session exists
        with authenticated_client.session_transaction() as sess:
            assert '_user_id' in sess
        
        # Logout
        authenticated_client.get('/auth/logout')
        
        # Verify session was cleared
        with authenticated_client.session_transaction() as sess:
            assert '_user_id' not in sess
    
    def test_session_persistence(self, client, admin_user):
        """Test session persistence across requests."""
        # Login
        client.post('/auth/login', data={
            'username': 'admin_test',
            'password': 'admin123'
        })
        
        # Make authenticated request
        response = client.get('/dashboard')
        assert response.status_code == 200
        
        # Make another authenticated request
        response = client.get('/admin/dashboard')
        assert response.status_code == 200


class TestPasswordSecurity:
    """Test cases for password security."""
    
    def test_password_hashing(self, db_session):
        """Test password hashing security."""
        user = User(username='testuser', email='test@example.com')
        password = 'securepassword123'
        
        user.set_password(password)
        
        # Password should be hashed
        assert user.password_hash != password
        assert len(user.password_hash) > 50  # Hashed passwords are long
        
        # Should be able to verify correct password
        assert user.check_password(password) is True
        assert user.check_password('wrongpassword') is False
    
    def test_password_reset_token_security(self, db_session):
        """Test password reset token security."""
        user = User(username='testuser', email='test@example.com')
        db_session.add(user)
        db_session.commit()
        
        token1 = user.generate_reset_token()
        token2 = user.generate_reset_token()
        
        # Tokens should be different each time
        assert token1 != token2
        
        # Token should be long and secure
        assert len(token1) > 20
        
        # Token should expire
        assert user.reset_token_expiry > datetime.utcnow()
        assert user.reset_token_expiry < datetime.utcnow() + timedelta(hours=2)
    
    def test_password_complexity_validation(self, client):
        """Test password complexity validation."""
        # Test weak password
        response = client.post('/auth/register', data={
            'username': 'testuser',
            'email': 'test@example.com',
            'password': '123',
            'password2': '123',
            'role': 'PATIENT'
        })
        
        assert response.status_code == 200
        # Should show validation error for weak password


class TestCSRFProtection:
    """Test cases for CSRF protection."""
    
    def test_csrf_token_in_forms(self, client):
        """Test CSRF token presence in forms."""
        response = client.get('/auth/login')
        assert response.status_code == 200
        assert b'csrf_token' in response.data
    
    def test_csrf_protection_on_post(self, client):
        """Test CSRF protection on POST requests."""
        # This test would need to be implemented based on the specific
        # CSRF protection mechanism used in the application
        pass