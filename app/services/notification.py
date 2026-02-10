"""
Notification Service

This module provides services for managing admin notifications
about pending user approvals and other system events.
"""

from datetime import datetime, timedelta
from sqlalchemy import and_
from app import db
from app.models.approval import PendingNotification, NotificationType
from app.models.user import User, UserRole, ApprovalStatus


class NotificationService:
    """Service for managing admin notifications."""
    
    @staticmethod
    def get_unread_notifications(user_id=None):
        """
        Get unread notifications for admin users.
        
        Args:
            user_id (int, optional): Specific user ID to get notifications for
            
        Returns:
            list: List of unread notifications
        """
        query = PendingNotification.query.filter_by(is_read=False)
        
        if user_id:
            query = query.filter_by(user_id=user_id)
        
        return query.order_by(PendingNotification.created_at.desc()).all()
    
    @staticmethod
    def get_unread_count():
        """
        Get count of unread notifications.
        
        Returns:
            int: Number of unread notifications
        """
        return PendingNotification.query.filter_by(is_read=False).count()
    
    @staticmethod
    def get_pending_approval_notifications():
        """
        Get all pending approval notifications.
        
        Returns:
            list: List of pending approval notifications
        """
        return PendingNotification.query.filter_by(
            notification_type=NotificationType.APPROVAL_REQUIRED,
            is_read=False
        ).order_by(PendingNotification.created_at.desc()).all()
    
    @staticmethod
    def get_overdue_approvals(days_threshold=7):
        """
        Get notifications for approvals that are overdue.
        
        Args:
            days_threshold (int): Number of days after which approval is considered overdue
            
        Returns:
            list: List of overdue approval notifications
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days_threshold)
        
        return PendingNotification.query.filter(
            and_(
                PendingNotification.notification_type == NotificationType.APPROVAL_REQUIRED,
                PendingNotification.is_read == False,
                PendingNotification.created_at <= cutoff_date
            )
        ).order_by(PendingNotification.created_at.asc()).all()
    
    @staticmethod
    def mark_notification_as_read(notification_id):
        """
        Mark a specific notification as read.
        
        Args:
            notification_id (int): ID of the notification to mark as read
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            notification = PendingNotification.query.get(notification_id)
            if notification:
                notification.mark_as_read()
                db.session.commit()
                return True
            return False
        except Exception:
            db.session.rollback()
            return False
    
    @staticmethod
    def mark_all_notifications_as_read():
        """
        Mark all unread notifications as read.
        
        Returns:
            int: Number of notifications marked as read
        """
        try:
            unread_notifications = PendingNotification.query.filter_by(is_read=False).all()
            count = len(unread_notifications)
            
            for notification in unread_notifications:
                notification.mark_as_read()
            
            db.session.commit()
            return count
        except Exception:
            db.session.rollback()
            return 0
    
    @staticmethod
    def mark_approval_notifications_as_read(user_id):
        """
        Mark all approval-related notifications for a specific user as read.
        This is typically called when a user is approved or rejected.
        
        Args:
            user_id (int): ID of the user whose notifications should be marked as read
            
        Returns:
            int: Number of notifications marked as read
        """
        try:
            notifications = PendingNotification.query.filter(
                and_(
                    PendingNotification.user_id == user_id,
                    PendingNotification.notification_type == NotificationType.APPROVAL_REQUIRED,
                    PendingNotification.is_read == False
                )
            ).all()
            
            count = len(notifications)
            for notification in notifications:
                notification.mark_as_read()
            
            db.session.commit()
            return count
        except Exception:
            db.session.rollback()
            return 0
    
    @staticmethod
    def create_approval_notification(user):
        """
        Create a notification for a user requiring approval.
        
        Args:
            user (User): User requiring approval
            
        Returns:
            PendingNotification: Created notification or None if failed
        """
        try:
            notification = PendingNotification(
                user_id=user.id,
                notification_type=NotificationType.APPROVAL_REQUIRED,
                title=f"New {user.role.value.lower()} registration requires approval",
                message=f"User '{user.username}' ({user.email}) has registered for a {user.role.value.lower()} account and requires admin approval."
            )
            db.session.add(notification)
            db.session.commit()
            return notification
        except Exception:
            db.session.rollback()
            return None
    
    @staticmethod
    def get_notification_summary():
        """
        Get a summary of notification statistics.
        
        Returns:
            dict: Dictionary containing notification statistics
        """
        total_unread = NotificationService.get_unread_count()
        
        # Get actual pending users count (more accurate than notification count)
        actual_pending_users = User.query.filter_by(approval_status=ApprovalStatus.PENDING).count()
        
        # Get overdue approvals based on actual pending users
        cutoff_date = datetime.utcnow() - timedelta(days=7)
        overdue_users = User.query.filter(
            and_(
                User.approval_status == ApprovalStatus.PENDING,
                User.created_at <= cutoff_date
            )
        ).count()
        
        return {
            'total_unread': total_unread,
            'pending_approvals': actual_pending_users,  # Use actual count instead of notification count
            'overdue_approvals': overdue_users
        }
    
    @staticmethod
    def cleanup_old_notifications(days_to_keep=30):
        """
        Clean up old read notifications to prevent database bloat.
        
        Args:
            days_to_keep (int): Number of days to keep read notifications
            
        Returns:
            int: Number of notifications deleted
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
            
            old_notifications = PendingNotification.query.filter(
                and_(
                    PendingNotification.is_read == True,
                    PendingNotification.read_at <= cutoff_date
                )
            ).all()
            
            count = len(old_notifications)
            for notification in old_notifications:
                db.session.delete(notification)
            
            db.session.commit()
            return count
        except Exception:
            db.session.rollback()
            return 0
    
    @staticmethod
    def cleanup_stale_approval_notifications():
        """
        Clean up stale approval notifications for users who are no longer pending.
        This should be called periodically to keep notification counts accurate.
        
        Returns:
            int: Number of stale notifications cleaned up
        """
        try:
            # Get all unread approval notifications
            approval_notifications = PendingNotification.query.filter_by(
                notification_type=NotificationType.APPROVAL_REQUIRED,
                is_read=False
            ).all()
            
            stale_count = 0
            for notification in approval_notifications:
                # Check if the user still exists and is still pending
                user = User.query.get(notification.user_id)
                
                if not user or user.approval_status != ApprovalStatus.PENDING:
                    notification.mark_as_read()
                    stale_count += 1
            
            if stale_count > 0:
                db.session.commit()
            
            return stale_count
        except Exception:
            db.session.rollback()
            return 0