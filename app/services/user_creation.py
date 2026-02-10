"""
User Creation Service

This module provides services for creating users with proper approval logic
based on who is creating the user and what role they are being assigned.
"""

from datetime import datetime
from flask_login import current_user
from app import db
from app.models.user import User, UserRole, ApprovalStatus
from app.models.approval import UserApprovalLog, PendingNotification, ApprovalAction, NotificationType


class UserCreationService:
    """Service for creating users with approval workflow."""
    
    @staticmethod
    def can_create_user(creator_role, target_role):
        """
        Check if a user with creator_role can create a user with target_role.
        
        Args:
            creator_role (UserRole): Role of the user creating the account
            target_role (UserRole): Role being assigned to the new user
            
        Returns:
            bool: True if creation is allowed, False otherwise
        """
        if creator_role == UserRole.ADMIN:
            # Admins can create any type of user
            return True
        elif creator_role == UserRole.RECEPTION_MANAGER:
            # Reception managers can create doctors, nurses, and patients
            return target_role in [UserRole.DOCTOR, UserRole.NURSE, UserRole.PATIENT]
        else:
            # Other roles cannot create users through staff interface
            return False
    
    @staticmethod
    def determine_approval_status(creator_role, target_role, is_self_registration=False):
        """
        Determine the initial approval status for a new user.
        
        Args:
            creator_role (UserRole): Role of the user creating the account
            target_role (UserRole): Role being assigned to the new user
            is_self_registration (bool): Whether this is self-registration
            
        Returns:
            ApprovalStatus: Initial approval status for the user
        """
        if is_self_registration:
            # Self-registered users always need approval
            return ApprovalStatus.PENDING
        elif creator_role == UserRole.ADMIN:
            # Admin-created users are automatically approved
            return ApprovalStatus.APPROVED
        elif creator_role == UserRole.RECEPTION_MANAGER and target_role in [UserRole.DOCTOR, UserRole.NURSE, UserRole.PATIENT]:
            # Reception manager created doctors/nurses/patients are automatically approved
            return ApprovalStatus.APPROVED
        else:
            # All other cases require approval
            return ApprovalStatus.PENDING
    
    @staticmethod
    def create_user(username, email, password, role, creator=None, is_self_registration=False):
        """
        Create a new user with appropriate approval status.
        
        Args:
            username (str): Username for the new user
            email (str): Email for the new user
            password (str): Password for the new user
            role (UserRole): Role to assign to the new user
            creator (User, optional): User creating this account
            is_self_registration (bool): Whether this is self-registration
            
        Returns:
            tuple: (success: bool, user: User or None, message: str)
        """
        try:
            # Validate creator permissions if not self-registration
            if not is_self_registration and creator:
                if not UserCreationService.can_create_user(creator.role, role):
                    return False, None, f"You do not have permission to create {role.value} users."
            
            # Check for existing users
            existing_user = User.query.filter(
                (User.username == username) | (User.email == email)
            ).first()
            
            if existing_user:
                if existing_user.username == username:
                    return False, None, "Username already exists."
                else:
                    return False, None, "Email already exists."
            
            # Determine approval status
            creator_role = creator.role if creator else None
            approval_status = UserCreationService.determine_approval_status(
                creator_role, role, is_self_registration
            )
            
            # Create the user
            user = User(
                username=username,
                email=email,
                role=role,
                approval_status=approval_status,
                created_by=creator.id if creator else None,
                is_active=approval_status == ApprovalStatus.APPROVED
            )
            user.set_password(password)
            
            # If automatically approved, set approval details
            if approval_status == ApprovalStatus.APPROVED and creator:
                user.approved_by = creator.id
                user.approved_at = datetime.utcnow()
            
            db.session.add(user)
            db.session.flush()  # Get the user ID
            
            # Log the creation
            UserCreationService._log_user_creation(user, creator, approval_status)
            
            # Create notification if approval is needed
            if approval_status == ApprovalStatus.PENDING:
                UserCreationService._create_approval_notification(user)
            
            db.session.commit()
            
            # Prepare success message
            if approval_status == ApprovalStatus.APPROVED:
                message = f"User {username} created successfully and is ready to login."
            else:
                message = f"User {username} created successfully. Account is pending admin approval."
            
            return True, user, message
            
        except Exception as e:
            db.session.rollback()
            return False, None, f"Error creating user: {str(e)}"
    
    @staticmethod
    def _log_user_creation(user, creator, approval_status):
        """Log the user creation action."""
        log_entry = UserApprovalLog(
            user_id=user.id,
            action=ApprovalAction.CREATED,
            performed_by=creator.id if creator else None,
            previous_status=None,
            new_status=approval_status.value,
            reason=f"User created by {creator.username if creator else 'self-registration'}"
        )
        db.session.add(log_entry)
    
    @staticmethod
    def _create_approval_notification(user):
        """Create a notification for admins about pending approval."""
        notification = PendingNotification(
            user_id=user.id,
            notification_type=NotificationType.APPROVAL_REQUIRED,
            title=f"New user registration requires approval",
            message=f"User '{user.username}' ({user.email}) has registered for a {user.role.value} account and requires admin approval."
        )
        db.session.add(notification)
    
    @staticmethod
    def create_role_profile(user, profile_data=None):
        """
        Create role-specific profile for the user.
        
        Args:
            user (User): The user to create profile for
            profile_data (dict, optional): Additional profile data
            
        Returns:
            bool: True if profile created successfully, False otherwise
        """
        try:
            if user.role == UserRole.DOCTOR:
                from app.models.user import Doctor
                doctor_profile = Doctor(
                    id=user.id,
                    specialization=profile_data.get('specialization', '') if profile_data else '',
                    license_number=profile_data.get('license_number', '') if profile_data else '',
                    phone=profile_data.get('phone', '') if profile_data else '',
                    consultation_fee=profile_data.get('consultation_fee', 0.00) if profile_data else 0.00
                )
                db.session.add(doctor_profile)
                
            elif user.role == UserRole.PATIENT:
                from app.models.user import Patient
                patient_profile = Patient(
                    id=user.id,
                    date_of_birth=profile_data.get('date_of_birth') if profile_data else None,
                    gender=profile_data.get('gender', '') if profile_data else '',
                    phone=profile_data.get('phone', '') if profile_data else '',
                    address=profile_data.get('address', '') if profile_data else '',
                    emergency_contact=profile_data.get('emergency_contact', '') if profile_data else '',
                    medical_history=profile_data.get('medical_history', '') if profile_data else ''
                )
                db.session.add(patient_profile)
            
            db.session.commit()
            return True
            
        except Exception as e:
            db.session.rollback()
            return False


class ApprovalService:
    """Service for managing user approval actions."""
    
    @staticmethod
    def approve_user(user_id, approver, reason=None):
        """
        Approve a pending user account.
        
        Args:
            user_id (int): ID of the user to approve
            approver (User): User performing the approval
            reason (str, optional): Reason for approval
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            user = User.query.get(user_id)
            if not user:
                return False, "User not found."
            
            if user.approval_status != ApprovalStatus.PENDING:
                return False, f"User is already {user.approval_status.value.lower()}."
            
            # Update user status
            previous_status = user.approval_status.value
            user.approve(approver)
            
            # Log the approval
            log_entry = UserApprovalLog(
                user_id=user.id,
                action=ApprovalAction.APPROVED,
                performed_by=approver.id,
                previous_status=previous_status,
                new_status=ApprovalStatus.APPROVED.value,
                reason=reason or f"Approved by {approver.username}"
            )
            db.session.add(log_entry)
            
            # Create approval notification
            notification = PendingNotification(
                user_id=user.id,
                notification_type=NotificationType.USER_APPROVED,
                title="Account Approved",
                message=f"Your account has been approved by {approver.username}. You can now login to the system."
            )
            db.session.add(notification)
            
            db.session.commit()
            return True, f"User {user.username} approved successfully."
            
        except Exception as e:
            db.session.rollback()
            return False, f"Error approving user: {str(e)}"
    
    @staticmethod
    def reject_user(user_id, approver, reason=None):
        """
        Reject a pending user account.
        
        Args:
            user_id (int): ID of the user to reject
            approver (User): User performing the rejection
            reason (str, optional): Reason for rejection
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            user = User.query.get(user_id)
            if not user:
                return False, "User not found."
            
            if user.approval_status != ApprovalStatus.PENDING:
                return False, f"User is already {user.approval_status.value.lower()}."
            
            # Update user status
            previous_status = user.approval_status.value
            user.reject(approver)
            
            # Log the rejection
            log_entry = UserApprovalLog(
                user_id=user.id,
                action=ApprovalAction.REJECTED,
                performed_by=approver.id,
                previous_status=previous_status,
                new_status=ApprovalStatus.REJECTED.value,
                reason=reason or f"Rejected by {approver.username}"
            )
            db.session.add(log_entry)
            
            # Create rejection notification
            notification = PendingNotification(
                user_id=user.id,
                notification_type=NotificationType.USER_REJECTED,
                title="Account Rejected",
                message=f"Your account registration has been rejected by {approver.username}. {reason or ''}"
            )
            db.session.add(notification)
            
            db.session.commit()
            return True, f"User {user.username} rejected successfully."
            
        except Exception as e:
            db.session.rollback()
            return False, f"Error rejecting user: {str(e)}"
    
    @staticmethod
    def get_pending_approvals():
        """
        Get all users pending approval.
        
        Returns:
            list: List of users with pending approval status
        """
        return User.query.filter_by(approval_status=ApprovalStatus.PENDING).order_by(User.created_at.desc()).all()
    
    @staticmethod
    def get_pending_count():
        """
        Get count of users pending approval.
        
        Returns:
            int: Number of users pending approval
        """
        return User.query.filter_by(approval_status=ApprovalStatus.PENDING).count()