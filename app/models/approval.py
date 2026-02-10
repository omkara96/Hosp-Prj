"""
User Approval Models

This module contains models for tracking user approval actions,
notifications, and audit logs.
"""

from datetime import datetime
from enum import Enum
from app import db


class ApprovalAction(Enum):
    """Enumeration for approval actions."""
    CREATED = "CREATED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    DISABLED = "DISABLED"
    ENABLED = "ENABLED"


class NotificationType(Enum):
    """Enumeration for notification types."""
    USER_REGISTRATION = "USER_REGISTRATION"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    USER_APPROVED = "USER_APPROVED"
    USER_REJECTED = "USER_REJECTED"


class UserApprovalLog(db.Model):
    """Model for tracking user approval actions and changes."""
    __tablename__ = 'user_approval_logs'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action = db.Column(db.Enum(ApprovalAction), nullable=False)
    performed_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    reason = db.Column(db.Text)
    previous_status = db.Column(db.String(50))
    new_status = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id], backref='approval_logs')
    performer = db.relationship('User', foreign_keys=[performed_by])
    
    def __repr__(self):
        return f'<UserApprovalLog {self.id}: {self.action.value} for {self.user.username}>'


class PendingNotification(db.Model):
    """Model for tracking admin notifications about pending approvals."""
    __tablename__ = 'pending_notifications'
    
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    notification_type = db.Column(db.Enum(NotificationType), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text)
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    read_at = db.Column(db.DateTime)
    
    # Relationships
    user = db.relationship('User', backref='notifications')
    
    def mark_as_read(self):
        """Mark notification as read."""
        self.is_read = True
        self.read_at = datetime.utcnow()
    
    def __repr__(self):
        return f'<PendingNotification {self.id}: {self.title}>'