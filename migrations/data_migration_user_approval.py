#!/usr/bin/env python3
"""
Data Migration Script for User Approval System

This script handles the data migration for the user approval system,
ensuring existing users are properly configured with approval status
and tracking information.
"""

import sys
import os
from datetime import datetime

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models.user import User, UserRole, ApprovalStatus
from app.models.approval import UserApprovalLog, ApprovalAction


def migrate_existing_users():
    """
    Migrate existing users to have proper approval status and tracking.
    
    Requirements addressed:
    - 1.1: Admin created users should be automatically approved
    - 2.1: Users should have proper approval status
    - 2.2: System should track approval status changes
    """
    app = create_app()
    
    with app.app_context():
        print("Starting user approval system data migration...")
        
        # Get all users that need migration
        users_to_migrate = User.query.filter(
            db.or_(
                User.approval_status == ApprovalStatus.PENDING,
                User.approved_by.is_(None),
                User.approved_at.is_(None)
            )
        ).all()
        
        print(f"Found {len(users_to_migrate)} users that need migration")
        
        # Get the admin user to use as the approver for system migrations
        admin_user = User.query.filter_by(role=UserRole.ADMIN).first()
        if not admin_user:
            print("ERROR: No admin user found. Cannot proceed with migration.")
            return False
        
        migration_count = 0
        
        for user in users_to_migrate:
            print(f"Migrating user: {user.username} (ID: {user.id}, Role: {user.role.value})")
            
            # Determine if this user should be auto-approved
            should_approve = should_auto_approve_user(user)
            
            if should_approve:
                # Set approval status to APPROVED
                user.approval_status = ApprovalStatus.APPROVED
                user.approved_by = admin_user.id
                user.approved_at = datetime.utcnow()
                user.is_active = True
                
                # Set created_by if not already set
                if not user.created_by:
                    user.created_by = admin_user.id  # Assume admin created existing users
                
                # Create approval log entry
                log_entry = UserApprovalLog(
                    user_id=user.id,
                    action=ApprovalAction.APPROVED,
                    performed_by=admin_user.id,
                    previous_status="PENDING",
                    new_status="APPROVED",
                    reason="System migration - existing user auto-approved"
                )
                db.session.add(log_entry)
                
                print(f"  -> Approved user {user.username}")
                migration_count += 1
            else:
                # Keep as pending but ensure proper tracking
                if not user.created_by:
                    user.created_by = None  # Self-registered users
                
                # Create creation log entry if needed
                existing_log = UserApprovalLog.query.filter_by(
                    user_id=user.id,
                    action=ApprovalAction.CREATED
                ).first()
                
                if not existing_log:
                    log_entry = UserApprovalLog(
                        user_id=user.id,
                        action=ApprovalAction.CREATED,
                        performed_by=user.created_by,
                        new_status="PENDING",
                        reason="System migration - user creation logged"
                    )
                    db.session.add(log_entry)
                
                print(f"  -> Kept user {user.username} as pending")
        
        try:
            db.session.commit()
            print(f"Successfully migrated {migration_count} users")
            return True
        except Exception as e:
            db.session.rollback()
            print(f"ERROR during migration: {str(e)}")
            return False


def should_auto_approve_user(user):
    """
    Determine if a user should be auto-approved during migration.
    
    Auto-approve criteria:
    - Admin users (system critical)
    - Reception managers (staff)
    - Doctors and patients created before approval system (existing users)
    
    Keep pending:
    - Users that appear to be self-registered test accounts
    """
    # Always approve admin and reception manager users
    if user.role in [UserRole.ADMIN, UserRole.RECEPTION_MANAGER]:
        return True
    
    # Check if this looks like a test/self-registered user
    test_indicators = [
        'test' in user.username.lower(),
        'self_registered' in user.username.lower(),
        user.created_at > datetime(2026, 1, 10, 12, 0, 0)  # Created after approval system development
    ]
    
    # If it looks like a test user, keep it pending
    if any(test_indicators):
        return False
    
    # Otherwise, approve existing doctors and patients (they were created before approval system)
    return True


def verify_migration():
    """Verify that the migration was successful."""
    app = create_app()
    
    with app.app_context():
        print("\nVerifying migration results...")
        
        # Check user counts by status
        total_users = User.query.count()
        approved_users = User.query.filter_by(approval_status=ApprovalStatus.APPROVED).count()
        pending_users = User.query.filter_by(approval_status=ApprovalStatus.PENDING).count()
        rejected_users = User.query.filter_by(approval_status=ApprovalStatus.REJECTED).count()
        
        print(f"Total users: {total_users}")
        print(f"Approved users: {approved_users}")
        print(f"Pending users: {pending_users}")
        print(f"Rejected users: {rejected_users}")
        
        # Check that all admin users are approved
        admin_users = User.query.filter_by(role=UserRole.ADMIN).all()
        unapproved_admins = [u for u in admin_users if u.approval_status != ApprovalStatus.APPROVED]
        
        if unapproved_admins:
            print(f"WARNING: {len(unapproved_admins)} admin users are not approved!")
            for admin in unapproved_admins:
                print(f"  - {admin.username} (Status: {admin.approval_status.value})")
        else:
            print("✓ All admin users are approved")
        
        # Check approval logs
        total_logs = UserApprovalLog.query.count()
        print(f"Total approval log entries: {total_logs}")
        
        # Check users with missing approval tracking
        users_missing_tracking = User.query.filter(
            User.approval_status == ApprovalStatus.APPROVED,
            User.approved_by.is_(None)
        ).count()
        
        if users_missing_tracking > 0:
            print(f"WARNING: {users_missing_tracking} approved users missing approval tracking")
        else:
            print("✓ All approved users have proper tracking")
        
        return unapproved_admins == [] and users_missing_tracking == 0


def test_migration_with_sample_data():
    """Test the migration logic with sample scenarios."""
    app = create_app()
    
    with app.app_context():
        print("\nTesting migration logic with sample data...")
        
        # Test cases for should_auto_approve_user function
        test_cases = [
            # (username, role, created_at, expected_result, description)
            ("admin", UserRole.ADMIN, datetime(2026, 1, 1), True, "Admin user should be approved"),
            ("reception_mgr", UserRole.RECEPTION_MANAGER, datetime(2026, 1, 1), True, "Reception manager should be approved"),
            ("dr_smith", UserRole.DOCTOR, datetime(2026, 1, 5), True, "Existing doctor should be approved"),
            ("patient_jones", UserRole.PATIENT, datetime(2026, 1, 5), True, "Existing patient should be approved"),
            ("testuser_123", UserRole.PATIENT, datetime(2026, 1, 10, 14, 0), False, "Test user should remain pending"),
            ("self_registered", UserRole.PATIENT, datetime(2026, 1, 10, 15, 0), False, "Self-registered user should remain pending"),
        ]
        
        all_passed = True
        
        for username, role, created_at, expected, description in test_cases:
            # Create a mock user object
            class MockUser:
                def __init__(self, username, role, created_at):
                    self.username = username
                    self.role = role
                    self.created_at = created_at
            
            mock_user = MockUser(username, role, created_at)
            result = should_auto_approve_user(mock_user)
            
            if result == expected:
                print(f"✓ {description}")
            else:
                print(f"✗ {description} (Expected: {expected}, Got: {result})")
                all_passed = False
        
        return all_passed


def main():
    """Main migration function."""
    print("User Approval System Data Migration")
    print("=" * 50)
    
    # Test migration logic first
    if not test_migration_with_sample_data():
        print("Migration logic tests failed. Aborting migration.")
        return False
    
    # Run the actual migration
    if not migrate_existing_users():
        print("Migration failed. Please check the errors above.")
        return False
    
    # Verify the migration
    if not verify_migration():
        print("Migration verification failed. Please review the results.")
        return False
    
    print("\n" + "=" * 50)
    print("Migration completed successfully!")
    print("All existing users have been properly configured for the approval system.")
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)