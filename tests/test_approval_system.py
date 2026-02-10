"""
User Approval System Tests

This module contains comprehensive tests for the user approval system
including approval status transitions, user creation with different roles,
login validation, admin interface functionality, and audit logging.
"""

import pytest
from datetime import datetime, timedelta
from app.models.user import User, UserRole, ApprovalStatus
from app.models.approval import UserApprovalLog, PendingNotification, ApprovalAction, NotificationType
from app.services.user_creation import UserCreationService, ApprovalService
from app.services.notification import NotificationService


class TestApprovalStatusTransitions:
    """Test approval status transitions and user account management."""
    
    def test_user_approve_method(self, db_session, admin_user):
        """Test user.approve() method updates status correctly."""
        # Create pending user
        user = User(
            username='pending_user',
            email='pending@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Approve the user
        user.approve(admin_user)
        db_session.commit()
        
        # Verify status changes
        assert user.approval_status == ApprovalStatus.APPROVED
        assert user.approved_by == admin_user.id
        assert user.approved_at is not None
        assert user.is_active is True
        assert user.can_login() is True
    
    def test_user_reject_method(self, db_session, admin_user):
        """Test user.reject() method updates status correctly."""
        # Create pending user
        user = User(
            username='pending_user_reject',
            email='pending_reject@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Reject the user
        user.reject(admin_user)
        db_session.commit()
        
        # Verify status changes
        assert user.approval_status == ApprovalStatus.REJECTED
        assert user.approved_by == admin_user.id
        assert user.approved_at is not None
        assert user.is_active is False
        assert user.can_login() is False
    
    def test_can_login_method_various_states(self, db_session):
        """Test can_login() method with various user states."""
        # Approved and active user
        approved_user = User(
            username='approved_user',
            email='approved@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.APPROVED,
            is_active=True
        )
        assert approved_user.can_login() is True
        
        # Pending user
        pending_user = User(
            username='pending_user',
            email='pending@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING,
            is_active=False
        )
        assert pending_user.can_login() is False


class TestUserCreationService:
    """Test user creation with different creator roles."""
    
    def test_admin_can_create_any_role(self, admin_user):
        """Test that admin can create users of any role."""
        roles_to_test = [UserRole.ADMIN, UserRole.DOCTOR, UserRole.PATIENT, UserRole.RECEPTION_MANAGER]
        
        for role in roles_to_test:
            assert UserCreationService.can_create_user(admin_user.role, role) is True
    
    def test_reception_manager_permissions(self, reception_user):
        """Test reception manager can only create doctors and patients."""
        # Can create doctors and patients
        assert UserCreationService.can_create_user(reception_user.role, UserRole.DOCTOR) is True
        assert UserCreationService.can_create_user(reception_user.role, UserRole.PATIENT) is True
        
        # Cannot create admins or other reception managers
        assert UserCreationService.can_create_user(reception_user.role, UserRole.ADMIN) is False
        assert UserCreationService.can_create_user(reception_user.role, UserRole.RECEPTION_MANAGER) is False
    
    def test_admin_created_user_auto_approved(self, db_session, admin_user):
        """Test that admin-created users are automatically approved."""
        success, user, message = UserCreationService.create_user(
            username='admin_created_doctor',
            email='admin_doctor@test.com',
            password='password123',
            role=UserRole.DOCTOR,
            creator=admin_user
        )
        
        assert success is True
        assert user is not None
        assert user.approval_status == ApprovalStatus.APPROVED
        assert user.is_active is True
        assert user.created_by == admin_user.id
        assert user.approved_by == admin_user.id
        assert user.approved_at is not None
        assert "ready to login" in message


class TestApprovalService:
    """Test approval service functionality."""
    
    def test_approve_pending_user(self, db_session, admin_user):
        """Test approving a pending user."""
        # Create pending user
        user = User(
            username='pending_user_approve',
            email='pending_approve@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Approve the user
        success, message = ApprovalService.approve_user(user.id, admin_user, "Approved for testing")
        
        assert success is True
        assert "approved successfully" in message
        
        # Verify user status
        db_session.refresh(user)
        assert user.approval_status == ApprovalStatus.APPROVED
        assert user.is_active is True
        assert user.approved_by == admin_user.id
        assert user.approved_at is not None
    
    def test_get_pending_approvals(self, db_session):
        """Test getting list of pending approvals."""
        # Create users with different statuses
        pending_user1 = User(
            username='pending1',
            email='pending1@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING
        )
        pending_user1.set_password('password123')
        
        pending_user2 = User(
            username='pending2',
            email='pending2@test.com',
            role=UserRole.DOCTOR,
            approval_status=ApprovalStatus.PENDING
        )
        pending_user2.set_password('password123')
        
        approved_user = User(
            username='approved',
            email='approved@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.APPROVED
        )
        approved_user.set_password('password123')
        
        db_session.add_all([pending_user1, pending_user2, approved_user])
        db_session.commit()
        
        # Get pending approvals
        pending_users = ApprovalService.get_pending_approvals()
        
        assert len(pending_users) == 2
        assert pending_user1 in pending_users
        assert pending_user2 in pending_users
        assert approved_user not in pending_users


class TestAuditLogging:
    """Test audit logging functionality."""
    
    def test_user_creation_logged(self, db_session, admin_user):
        """Test that user creation is logged."""
        success, user, message = UserCreationService.create_user(
            username='logged_user',
            email='logged@test.com',
            password='password123',
            role=UserRole.PATIENT,
            creator=admin_user
        )
        
        assert success is True
        
        # Check that creation was logged
        log_entry = UserApprovalLog.query.filter_by(
            user_id=user.id,
            action=ApprovalAction.CREATED
        ).first()
        
        assert log_entry is not None
        assert log_entry.performed_by == admin_user.id
        assert log_entry.new_status == ApprovalStatus.APPROVED.value
        assert admin_user.username in log_entry.reason
    
    def test_approval_action_logged(self, db_session, admin_user):
        """Test that approval actions are logged."""
        # Create pending user
        user = User(
            username='pending_user_log',
            email='pending_log@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Approve user
        success, message = ApprovalService.approve_user(user.id, admin_user, "Test approval")
        assert success is True
        
        # Check approval log
        log_entry = UserApprovalLog.query.filter_by(
            user_id=user.id,
            action=ApprovalAction.APPROVED
        ).first()
        
        assert log_entry is not None
        assert log_entry.performed_by == admin_user.id
        assert log_entry.previous_status == ApprovalStatus.PENDING.value
        assert log_entry.new_status == ApprovalStatus.APPROVED.value
        assert "Test approval" in log_entry.reason


class TestLoginValidation:
    """Test login validation with different approval statuses."""
    
    def test_approved_user_can_login(self, client, db_session):
        """Test that approved users can login successfully."""
        # Create approved user
        user = User(
            username='approved_login',
            email='approved_login@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.APPROVED,
            is_active=True
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Attempt login (don't follow redirects to avoid template issues)
        response = client.post('/auth/login', data={
            'username': 'approved_login',
            'password': 'password123'
        })
        
        # Should redirect to dashboard (302 status)
        assert response.status_code == 302
        assert '/dashboard' in response.location or '/main/dashboard' in response.location
    
    def test_pending_user_cannot_login(self, client, db_session):
        """Test that pending users cannot login."""
        # Create pending user
        user = User(
            username='pending_login',
            email='pending_login@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Attempt login
        response = client.post('/auth/login', data={
            'username': 'pending_login',
            'password': 'password123'
        })
        
        # Should redirect to account disabled page (since is_active=False is checked first)
        assert response.status_code == 302
        assert '/auth/account-disabled' in response.location
    
    def test_rejected_user_cannot_login(self, client, db_session, admin_user):
        """Test that rejected users cannot login."""
        # Create rejected user
        user = User(
            username='rejected_login',
            email='rejected_login@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.REJECTED,
            is_active=False
        )
        user.set_password('password123')
        user.approved_by = admin_user.id
        user.approved_at = datetime.utcnow()
        db_session.add(user)
        db_session.commit()
        
        # Attempt login
        response = client.post('/auth/login', data={
            'username': 'rejected_login',
            'password': 'password123'
        })
        
        # Should redirect to account disabled page (since is_active=False is checked first)
        assert response.status_code == 302
        assert '/auth/account-disabled' in response.location
    
    def test_disabled_user_cannot_login(self, client, db_session, admin_user):
        """Test that disabled users cannot login."""
        # Create approved but disabled user
        user = User(
            username='disabled_login',
            email='disabled_login@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.APPROVED,
            is_active=False
        )
        user.set_password('password123')
        user.approved_by = admin_user.id
        user.approved_at = datetime.utcnow()
        db_session.add(user)
        db_session.commit()
        
        # Attempt login
        response = client.post('/auth/login', data={
            'username': 'disabled_login',
            'password': 'password123'
        })
        
        # Should redirect to account disabled page
        assert response.status_code == 302
        assert '/auth/account-disabled' in response.location
    
    def test_pending_user_with_active_flag_cannot_login(self, client, db_session):
        """Test that pending users with is_active=True still cannot login due to approval status."""
        # Create pending user with is_active=True (edge case)
        user = User(
            username='pending_active_login',
            email='pending_active_login@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING,
            is_active=True  # Active but not approved
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Attempt login
        response = client.post('/auth/login', data={
            'username': 'pending_active_login',
            'password': 'password123'
        })
        
        # Should redirect to pending approval page (since is_active=True, approval status is checked)
        assert response.status_code == 302
        assert '/auth/pending-approval' in response.location
    
    def test_rejected_user_with_active_flag_cannot_login(self, client, db_session, admin_user):
        """Test that rejected users with is_active=True still cannot login due to approval status."""
        # Create rejected user with is_active=True (edge case)
        user = User(
            username='rejected_active_login',
            email='rejected_active_login@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.REJECTED,
            is_active=True  # Active but rejected
        )
        user.set_password('password123')
        user.approved_by = admin_user.id
        user.approved_at = datetime.utcnow()
        db_session.add(user)
        db_session.commit()
        
        # Attempt login
        response = client.post('/auth/login', data={
            'username': 'rejected_active_login',
            'password': 'password123'
        })
        
        # Should redirect to account rejected page (since is_active=True, approval status is checked)
        assert response.status_code == 302
        assert '/auth/account-rejected' in response.location


class TestSelfRegistration:
    """Test self-registration flow and approval requirements."""
    
    def test_self_registration_creates_pending_user(self, client, db_session):
        """Test that self-registration creates a pending user."""
        response = client.post('/auth/register', data={
            'username': 'self_registered',
            'email': 'self@test.com',
            'password': 'password123',
            'password2': 'password123',
            'role': 'PATIENT',
            'patient_phone': '555-0123',
            'address': '123 Test St',
            'emergency_contact': 'John Doe - 555-0456'
        })
        
        # Should redirect to login page after successful registration
        assert response.status_code == 302
        assert '/auth/login' in response.location
        
        # Check user was created with pending status
        user = User.query.filter_by(username='self_registered').first()
        assert user is not None
        assert user.approval_status == ApprovalStatus.PENDING
        assert user.is_active is False
        assert user.created_by is None  # Self-registration
        assert user.can_login() is False
    
    def test_self_registration_creates_notification(self, client, db_session):
        """Test that self-registration creates admin notification."""
        response = client.post('/auth/register', data={
            'username': 'notify_test',
            'email': 'notify@test.com',
            'password': 'password123',
            'password2': 'password123',
            'role': 'DOCTOR',
            'specialization': 'Cardiology',
            'license_number': 'DOC123',
            'doctor_phone': '555-0789'
        })
        
        # Should redirect to login page after successful registration
        assert response.status_code == 302
        assert '/auth/login' in response.location
        
        # Check notification was created
        user = User.query.filter_by(username='notify_test').first()
        notification = PendingNotification.query.filter_by(
            user_id=user.id,
            notification_type=NotificationType.APPROVAL_REQUIRED
        ).first()
        
        assert notification is not None
        assert not notification.is_read
        assert 'requires approval' in notification.title


class TestAdminApprovalInterface:
    """Test admin approval interface functionality."""
    
    def test_pending_approvals_page_access(self, authenticated_client, db_session):
        """Test that admin can access pending approvals page."""
        # Create pending user
        user = User(
            username='pending_interface',
            email='pending_interface@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        response = authenticated_client.get('/admin/approvals')
        assert response.status_code == 200
        assert b'Pending Approvals' in response.data
        assert b'pending_interface' in response.data
    
    def test_approve_user_via_interface(self, authenticated_client, db_session):
        """Test approving user through admin interface."""
        # Create pending user
        user = User(
            username='interface_approve',
            email='interface_approve@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Approve via interface
        response = authenticated_client.post(f'/admin/approvals/{user.id}/approve', data={
            'reason': 'Approved via interface test'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'approved successfully' in response.data
        
        # Check user status
        db_session.refresh(user)
        assert user.approval_status == ApprovalStatus.APPROVED
        assert user.is_active is True
    
    def test_reject_user_via_interface(self, authenticated_client, db_session):
        """Test rejecting user through admin interface."""
        # Create pending user
        user = User(
            username='interface_reject',
            email='interface_reject@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Reject via interface
        response = authenticated_client.post(f'/admin/approvals/{user.id}/reject', data={
            'reason': 'Rejected via interface test'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'rejected successfully' in response.data
        
        # Check user status
        db_session.refresh(user)
        assert user.approval_status == ApprovalStatus.REJECTED
        assert user.is_active is False
    
    def test_bulk_approve_users(self, authenticated_client, db_session):
        """Test bulk approval functionality."""
        # Create multiple pending users
        users = []
        for i in range(3):
            user = User(
                username=f'bulk_user_{i}',
                email=f'bulk_{i}@test.com',
                role=UserRole.PATIENT,
                approval_status=ApprovalStatus.PENDING,
                is_active=False
            )
            user.set_password('password123')
            users.append(user)
            db_session.add(user)
        db_session.commit()
        
        # Bulk approve
        user_ids = [str(user.id) for user in users]
        response = authenticated_client.post('/admin/approvals/bulk-approve', data={
            'user_ids': user_ids,
            'reason': 'Bulk approval test'
        }, follow_redirects=True)
        
        assert response.status_code == 200
        assert b'Successfully approved 3 users' in response.data
        
        # Check all users are approved
        for user in users:
            db_session.refresh(user)
            assert user.approval_status == ApprovalStatus.APPROVED
            assert user.is_active is True


class TestNotificationSystem:
    """Test notification system functionality."""
    
    def test_notification_creation_on_registration(self, db_session):
        """Test that notifications are created when users register."""
        # Create user using service (simulates registration)
        success, user, message = UserCreationService.create_user(
            username='notification_user',
            email='notification@test.com',
            password='password123',
            role=UserRole.PATIENT,
            is_self_registration=True
        )
        
        assert success is True
        
        # Check notification was created
        notification = PendingNotification.query.filter_by(
            user_id=user.id,
            notification_type=NotificationType.APPROVAL_REQUIRED
        ).first()
        
        assert notification is not None
        assert not notification.is_read
        assert 'requires approval' in notification.title
    
    def test_get_unread_notifications(self, db_session):
        """Test getting unread notifications."""
        # Create user and notification
        user = User(
            username='unread_test',
            email='unread@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.flush()
        
        notification = PendingNotification(
            user_id=user.id,
            notification_type=NotificationType.APPROVAL_REQUIRED,
            title='Test notification',
            message='Test message'
        )
        db_session.add(notification)
        db_session.commit()
        
        # Get unread notifications
        unread = NotificationService.get_unread_notifications()
        assert len(unread) == 1
        assert unread[0].id == notification.id
    
    def test_mark_notification_as_read(self, db_session):
        """Test marking notifications as read."""
        # Create notification
        user = User(
            username='mark_read_test',
            email='mark_read@test.com',
            role=UserRole.PATIENT
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.flush()
        
        notification = PendingNotification(
            user_id=user.id,
            notification_type=NotificationType.APPROVAL_REQUIRED,
            title='Mark read test',
            message='Test message'
        )
        db_session.add(notification)
        db_session.commit()
        
        # Mark as read
        success = NotificationService.mark_notification_as_read(notification.id)
        assert success is True
        
        # Check it's marked as read
        db_session.refresh(notification)
        assert notification.is_read is True
        assert notification.read_at is not None
    
    def test_get_overdue_approvals(self, db_session):
        """Test getting overdue approval notifications."""
        # Create old notification (8 days ago)
        old_date = datetime.utcnow() - timedelta(days=8)
        
        user = User(
            username='overdue_test',
            email='overdue@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.flush()
        
        notification = PendingNotification(
            user_id=user.id,
            notification_type=NotificationType.APPROVAL_REQUIRED,
            title='Overdue test',
            message='Test message',
            created_at=old_date
        )
        db_session.add(notification)
        db_session.commit()
        
        # Get overdue approvals (default 7 days)
        overdue = NotificationService.get_overdue_approvals()
        assert len(overdue) == 1
        assert overdue[0].id == notification.id


class TestUserAccountDisabling:
    """Test user account disabling functionality."""
    
    def test_disable_user_account(self, db_session, admin_user):
        """Test disabling a user account."""
        # Create approved user
        user = User(
            username='disable_test',
            email='disable@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.APPROVED,
            is_active=True
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Disable user
        user.disable(admin_user)
        db_session.commit()
        
        # Check user is disabled
        assert user.is_active is False
        assert user.can_login() is False
        
        # Check log entry was created
        log_entry = UserApprovalLog.query.filter_by(
            user_id=user.id,
            action=ApprovalAction.DISABLED
        ).first()
        
        assert log_entry is not None
        assert log_entry.performed_by == admin_user.id
        assert log_entry.previous_status == "ACTIVE"
        assert log_entry.new_status == "DISABLED"
    
    def test_enable_user_account(self, db_session, admin_user):
        """Test enabling a disabled user account."""
        # Create approved but disabled user
        user = User(
            username='enable_test',
            email='enable@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.APPROVED,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Enable user
        user.enable(admin_user)
        db_session.commit()
        
        # Check user is enabled
        assert user.is_active is True
        assert user.can_login() is True
        
        # Check log entry was created
        log_entry = UserApprovalLog.query.filter_by(
            user_id=user.id,
            action=ApprovalAction.ENABLED
        ).first()
        
        assert log_entry is not None
        assert log_entry.performed_by == admin_user.id
        assert log_entry.previous_status == "DISABLED"
        assert log_entry.new_status == "ACTIVE"
    
    def test_bulk_disable_users(self, client, db_session, admin_user):
        """Test bulk disabling multiple users."""
        # Create multiple approved users
        users = []
        for i in range(3):
            user = User(
                username=f'bulk_disable_test_{i}',
                email=f'bulk_disable_{i}@test.com',
                password_hash='hashed_password',
                role=UserRole.PATIENT,
                approval_status=ApprovalStatus.APPROVED,
                is_active=True
            )
            db_session.add(user)
            users.append(user)
        
        db_session.commit()
        
        # Login as admin
        with client.session_transaction() as sess:
            sess['_user_id'] = str(admin_user.id)
            sess['_fresh'] = True
        
        # Perform bulk disable
        response = client.post('/admin/users/bulk-disable', data={
            'user_ids': [str(user.id) for user in users],
            'reason': 'Test bulk disable'
        })
        
        assert response.status_code == 302  # Redirect after success
        
        # Check all users are disabled
        for user in users:
            db_session.refresh(user)
            assert user.is_active is False
            
            # Check log entry exists
            log_entry = UserApprovalLog.query.filter_by(
                user_id=user.id,
                action=ApprovalAction.DISABLED
            ).first()
            assert log_entry is not None
            assert log_entry.performed_by == admin_user.id
    
    def test_bulk_enable_users(self, client, db_session, admin_user):
        """Test bulk enabling multiple users."""
        # Create multiple approved but disabled users
        users = []
        for i in range(3):
            user = User(
                username=f'bulk_enable_test_{i}',
                email=f'bulk_enable_{i}@test.com',
                password_hash='hashed_password',
                role=UserRole.PATIENT,
                approval_status=ApprovalStatus.APPROVED,
                is_active=False
            )
            db_session.add(user)
            users.append(user)
        
        db_session.commit()
        
        # Login as admin
        with client.session_transaction() as sess:
            sess['_user_id'] = str(admin_user.id)
            sess['_fresh'] = True
        
        # Perform bulk enable
        response = client.post('/admin/users/bulk-enable', data={
            'user_ids': [str(user.id) for user in users],
            'reason': 'Test bulk enable'
        })
        
        assert response.status_code == 302  # Redirect after success
        
        # Check all users are enabled
        for user in users:
            db_session.refresh(user)
            assert user.is_active is True
            
            # Check log entry exists
            log_entry = UserApprovalLog.query.filter_by(
                user_id=user.id,
                action=ApprovalAction.ENABLED
            ).first()
            assert log_entry is not None
            assert log_entry.performed_by == admin_user.id


class TestRoleBasedUserCreation:
    """Test user creation permissions based on creator role."""
    
    def test_reception_manager_cannot_create_admin(self, db_session, reception_user):
        """Test that reception managers cannot create admin users."""
        success, user, message = UserCreationService.create_user(
            username='admin_attempt',
            email='admin_attempt@test.com',
            password='password123',
            role=UserRole.ADMIN,
            creator=reception_user
        )
        
        assert success is False
        assert user is None
        assert "do not have permission" in message
    
    def test_reception_manager_cannot_create_reception_manager(self, db_session, reception_user):
        """Test that reception managers cannot create other reception managers."""
        success, user, message = UserCreationService.create_user(
            username='reception_attempt',
            email='reception_attempt@test.com',
            password='password123',
            role=UserRole.RECEPTION_MANAGER,
            creator=reception_user
        )
        
        assert success is False
        assert user is None
        assert "do not have permission" in message
    
    def test_reception_manager_can_create_doctor(self, db_session, reception_user):
        """Test that reception managers can create doctor users."""
        success, user, message = UserCreationService.create_user(
            username='reception_doctor',
            email='reception_doctor@test.com',
            password='password123',
            role=UserRole.DOCTOR,
            creator=reception_user
        )
        
        assert success is True
        assert user is not None
        assert user.approval_status == ApprovalStatus.APPROVED
        assert user.is_active is True
        assert user.created_by == reception_user.id
    
    def test_reception_manager_can_create_patient(self, db_session, reception_user):
        """Test that reception managers can create patient users."""
        success, user, message = UserCreationService.create_user(
            username='reception_patient',
            email='reception_patient@test.com',
            password='password123',
            role=UserRole.PATIENT,
            creator=reception_user
        )
        
        assert success is True
        assert user is not None
        assert user.approval_status == ApprovalStatus.APPROVED
        assert user.is_active is True
        assert user.created_by == reception_user.id


class TestApprovalStatusTransitionsEdgeCases:
    """Test edge cases in approval status transitions."""
    
    def test_cannot_approve_already_approved_user(self, db_session, admin_user):
        """Test that already approved users cannot be approved again."""
        # Create approved user
        user = User(
            username='already_approved',
            email='already_approved@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.APPROVED,
            is_active=True
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Try to approve again
        success, message = ApprovalService.approve_user(user.id, admin_user)
        
        assert success is False
        assert "already approved" in message
    
    def test_cannot_reject_already_rejected_user(self, db_session, admin_user):
        """Test that already rejected users cannot be rejected again."""
        # Create rejected user
        user = User(
            username='already_rejected',
            email='already_rejected@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.REJECTED,
            is_active=False
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Try to reject again
        success, message = ApprovalService.reject_user(user.id, admin_user)
        
        assert success is False
        assert "already rejected" in message
    
    def test_approve_nonexistent_user(self, admin_user):
        """Test approving a non-existent user."""
        success, message = ApprovalService.approve_user(99999, admin_user)
        
        assert success is False
        assert "User not found" in message
    
    def test_reject_nonexistent_user(self, admin_user):
        """Test rejecting a non-existent user."""
        success, message = ApprovalService.reject_user(99999, admin_user)
        
        assert success is False
        assert "User not found" in message


class TestApprovalHistoryAndAuditTrail:
    """Test approval history and audit trail functionality."""
    
    def test_get_user_approval_history(self, db_session, admin_user):
        """Test getting approval history for a user."""
        # Create user and perform multiple actions
        user = User(
            username='history_test',
            email='history@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.flush()
        
        # Create initial log entry
        log1 = UserApprovalLog(
            user_id=user.id,
            action=ApprovalAction.CREATED,
            performed_by=admin_user.id,
            new_status=ApprovalStatus.PENDING.value,
            reason="User created"
        )
        db_session.add(log1)
        
        # Approve user
        user.approve(admin_user)
        log2 = UserApprovalLog(
            user_id=user.id,
            action=ApprovalAction.APPROVED,
            performed_by=admin_user.id,
            previous_status=ApprovalStatus.PENDING.value,
            new_status=ApprovalStatus.APPROVED.value,
            reason="User approved"
        )
        db_session.add(log2)
        db_session.commit()
        
        # Get approval history
        history = user.get_approval_history()
        
        assert len(history) == 2
        # History is ordered by created_at desc, so most recent first
        # But we need to check which one was created more recently
        created_log = None
        approved_log = None
        for log in history:
            if log.action == ApprovalAction.CREATED:
                created_log = log
            elif log.action == ApprovalAction.APPROVED:
                approved_log = log
        
        assert created_log is not None
        assert approved_log is not None
    
    def test_approval_log_contains_all_required_fields(self, db_session, admin_user):
        """Test that approval logs contain all required information."""
        # Create and approve user
        user = User(
            username='log_fields_test',
            email='log_fields@test.com',
            role=UserRole.PATIENT,
            approval_status=ApprovalStatus.PENDING
        )
        user.set_password('password123')
        db_session.add(user)
        db_session.commit()
        
        # Approve user
        success, message = ApprovalService.approve_user(user.id, admin_user, "Test approval with reason")
        assert success is True
        
        # Check log entry
        log_entry = UserApprovalLog.query.filter_by(
            user_id=user.id,
            action=ApprovalAction.APPROVED
        ).first()
        
        assert log_entry is not None
        assert log_entry.user_id == user.id
        assert log_entry.action == ApprovalAction.APPROVED
        assert log_entry.performed_by == admin_user.id
        assert log_entry.previous_status == ApprovalStatus.PENDING.value
        assert log_entry.new_status == ApprovalStatus.APPROVED.value
        assert "Test approval with reason" in log_entry.reason
        assert log_entry.created_at is not None