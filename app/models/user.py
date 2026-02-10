"""
User Models

This module contains user-related database models including
the base User model and role-specific extensions.
"""

from datetime import datetime, timedelta
from enum import Enum
import secrets
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db, login_manager


class UserRole(Enum):
    """Enumeration for user roles in the system."""
    ADMIN = "ADMIN"
    DOCTOR = "DOCTOR"
    NURSE = "NURSE"
    PATIENT = "PATIENT"
    RECEPTION_MANAGER = "RECEPTION_MANAGER"


class ApprovalStatus(Enum):
    """Enumeration for user approval status."""
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class User(UserMixin, db.Model):
    """Base user model with authentication and role management."""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(UserRole), nullable=False, default=UserRole.PATIENT)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Approval status fields
    approval_status = db.Column(db.Enum(ApprovalStatus), default=ApprovalStatus.PENDING, nullable=False, index=True)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    approved_at = db.Column(db.DateTime)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Password reset fields
    reset_token = db.Column(db.String(100), unique=True)
    reset_token_expiry = db.Column(db.DateTime)
    
    # Relationships for approval tracking
    creator = db.relationship('User', foreign_keys=[created_by], remote_side=[id], backref='created_users')
    approver = db.relationship('User', foreign_keys=[approved_by], remote_side=[id], backref='approved_users')
    
    def set_password(self, password):
        """Hash and set user password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if provided password matches stored hash."""
        return check_password_hash(self.password_hash, password)
    
    def generate_reset_token(self):
        """Generate a secure password reset token."""
        self.reset_token = secrets.token_urlsafe(32)
        self.reset_token_expiry = datetime.utcnow() + timedelta(hours=1)
        return self.reset_token
    
    def verify_reset_token(self, token):
        """Verify if the reset token is valid and not expired."""
        if not self.reset_token or not self.reset_token_expiry:
            return False
        if self.reset_token != token:
            return False
        if datetime.utcnow() > self.reset_token_expiry:
            return False
        return True
    
    def clear_reset_token(self):
        """Clear the reset token after use."""
        self.reset_token = None
        self.reset_token_expiry = None
    
    def can_login(self):
        """Check if user can login based on approval status and active status."""
        return (self.is_active and 
                self.approval_status == ApprovalStatus.APPROVED)
    
    def approve(self, approver_user):
        """Approve the user account."""
        self.approval_status = ApprovalStatus.APPROVED
        self.approved_by = approver_user.id
        self.approved_at = datetime.utcnow()
        self.is_active = True
    
    def reject(self, approver_user):
        """Reject the user account."""
        self.approval_status = ApprovalStatus.REJECTED
        self.approved_by = approver_user.id
        self.approved_at = datetime.utcnow()
        self.is_active = False
    
    def disable(self, performer=None):
        """Disable the user account."""
        from app.models.approval import UserApprovalLog, ApprovalAction
        from app import db
        
        if self.is_active:  # Only log if actually changing status
            self.is_active = False
            
            # Log the disable action
            if performer:
                log_entry = UserApprovalLog(
                    user_id=self.id,
                    action=ApprovalAction.DISABLED,
                    performed_by=performer.id,
                    previous_status="ACTIVE",
                    new_status="DISABLED",
                    reason=f"Account disabled by {performer.username}"
                )
                db.session.add(log_entry)
    
    def enable(self, performer=None):
        """Enable the user account (if approved)."""
        from app.models.approval import UserApprovalLog, ApprovalAction
        from app import db
        
        if self.approval_status == ApprovalStatus.APPROVED and not self.is_active:
            self.is_active = True
            
            # Log the enable action
            if performer:
                log_entry = UserApprovalLog(
                    user_id=self.id,
                    action=ApprovalAction.ENABLED,
                    performed_by=performer.id,
                    previous_status="DISABLED",
                    new_status="ACTIVE",
                    reason=f"Account enabled by {performer.username}"
                )
                db.session.add(log_entry)
    
    def get_approval_status_display(self):
        """Get human-readable approval status."""
        status_map = {
            ApprovalStatus.PENDING: 'Pending Approval',
            ApprovalStatus.APPROVED: 'Approved',
            ApprovalStatus.REJECTED: 'Rejected'
        }
        return status_map.get(self.approval_status, 'Unknown')
    
    def get_approval_history(self):
        """Get the approval history for this user."""
        from app.models.approval import UserApprovalLog
        return UserApprovalLog.query.filter_by(user_id=self.id).order_by(UserApprovalLog.created_at.desc()).all()
    
    def __repr__(self):
        return f'<User {self.username}>'


class Doctor(db.Model):
    """Doctor profile extension model."""
    __tablename__ = 'doctors'
    
    id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True, autoincrement=True)
    specialization = db.Column(db.String(100), nullable=False)
    license_number = db.Column(db.String(50), unique=True, nullable=False)
    phone = db.Column(db.String(20))
    consultation_fee = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    available_hours = db.Column(db.JSON)  # Store availability as JSON
    
    # Relationship to base user
    user = db.relationship('User', backref=db.backref('doctor_profile', uselist=False))
    
    def __repr__(self):
        return f'<Doctor {self.user.username} - {self.specialization}>'


class Patient(db.Model):
    """Patient profile extension model."""
    __tablename__ = 'patients'
    
    id = db.Column(db.Integer, db.ForeignKey('users.id'), primary_key=True, autoincrement=True)
    date_of_birth = db.Column(db.Date)
    gender = db.Column(db.String(10))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    emergency_contact = db.Column(db.String(100))
    medical_history = db.Column(db.Text)
    
    # Relationship to base user
    user = db.relationship('User', backref=db.backref('patient_profile', uselist=False))
    
    def __repr__(self):
        return f'<Patient {self.user.username}>'


@login_manager.user_loader
def load_user(user_id):
    """Flask-Login user loader callback."""
    return User.query.get(int(user_id))