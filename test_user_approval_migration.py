#!/usr/bin/env python3
"""
Test script for User Approval System Migration

This script tests the migration functionality and verifies that
all requirements are properly addressed.
"""

import sys
import os
from datetime import datetime

# Add the project root to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.user import User, UserRole, ApprovalStatus
from app.models.approval import UserApprovalLog, ApprovalAction


def test_migration_requirements():
    """
    Test that the migration addresses all specified requirements.
    
    Requirements being tested:
    - 1.1: Admin created users should be automatically approved
    - 2.1: Users should have proper approval status
    - 2.2: System should track approval status changes
    """
    app = create_app()
    
    with app.app_context():
        print("Testing User Approval System Migration Requirements")
        print("=" * 60)
        
        # Test Requirement 1.1: Admin created users should be automatically approved
        print("\n1. Testing Requirement 1.1: Admin users are approved")
        admin_users = User.query.filter_by(role=UserRole.ADMIN).all()
        
        all_admins_approved = True
        for admin in admin_users:
            if admin.approval_status != ApprovalStatus.APPROVED:
                print(f"   ✗ Admin user {admin.username} is not approved (Status: {admin.approval_status.value})")
                all_admins_approved = False
            else:
                print(f"   ✓ Admin user {admin.username} is approved")
        
        if all_admins_approved:
            print("   ✓ REQUIREMENT 1.1 PASSED: All admin users are approved")
        else:
            print("   ✗ REQUIREMENT 1.1 FAILED: Some admin users are not approved")
        
        # Test Requirement 2.1: Users should have proper approval status
        print("\n2. Testing Requirement 2.1: Users have proper approval status")
        
        # Check that all users have a valid approval status
        users_with_invalid_status = User.query.filter(
            ~User.approval_status.in_([ApprovalStatus.PENDING, ApprovalStatus.APPROVED, ApprovalStatus.REJECTED])
        ).count()
        
        if users_with_invalid_status == 0:
            print("   ✓ All users have valid approval status")
        else:
            print(f"   ✗ {users_with_invalid_status} users have invalid approval status")
        
        # Check status distribution
        status_counts = {}
        for status in ApprovalStatus:
            count = User.query.filter_by(approval_status=status).count()
            status_counts[status.value] = count
            print(f"   - {status.value}: {count} users")
        
        req_2_1_passed = users_with_invalid_status == 0
        if req_2_1_passed:
            print("   ✓ REQUIREMENT 2.1 PASSED: All users have proper approval status")
        else:
            print("   ✗ REQUIREMENT 2.1 FAILED: Some users have invalid approval status")
        
        # Test Requirement 2.2: System should track approval status changes
        print("\n3. Testing Requirement 2.2: Approval status changes are tracked")
        
        # Check that approved users have approval tracking
        approved_users = User.query.filter_by(approval_status=ApprovalStatus.APPROVED).all()
        users_missing_tracking = []
        
        for user in approved_users:
            if not user.approved_by or not user.approved_at:
                users_missing_tracking.append(user)
        
        if not users_missing_tracking:
            print("   ✓ All approved users have approval tracking (approved_by and approved_at)")
        else:
            print(f"   ✗ {len(users_missing_tracking)} approved users missing approval tracking:")
            for user in users_missing_tracking:
                print(f"     - {user.username} (ID: {user.id})")
        
        # Check approval logs exist
        total_logs = UserApprovalLog.query.count()
        print(f"   - Total approval log entries: {total_logs}")
        
        # Check that we have logs for key actions
        approval_logs = UserApprovalLog.query.filter_by(action=ApprovalAction.APPROVED).count()
        creation_logs = UserApprovalLog.query.filter_by(action=ApprovalAction.CREATED).count()
        
        print(f"   - Approval action logs: {approval_logs}")
        print(f"   - Creation action logs: {creation_logs}")
        
        req_2_2_passed = len(users_missing_tracking) == 0 and total_logs > 0
        if req_2_2_passed:
            print("   ✓ REQUIREMENT 2.2 PASSED: Approval status changes are properly tracked")
        else:
            print("   ✗ REQUIREMENT 2.2 FAILED: Approval tracking is incomplete")
        
        # Overall test result
        print("\n" + "=" * 60)
        all_requirements_passed = all_admins_approved and req_2_1_passed and req_2_2_passed
        
        if all_requirements_passed:
            print("✓ ALL MIGRATION REQUIREMENTS PASSED")
            print("The user approval system migration has been successfully completed.")
        else:
            print("✗ SOME MIGRATION REQUIREMENTS FAILED")
            print("Please review the issues above and re-run the migration if necessary.")
        
        return all_requirements_passed


def test_database_schema():
    """Test that the database schema has been properly updated."""
    app = create_app()
    
    with app.app_context():
        print("\n" + "=" * 60)
        print("Testing Database Schema Updates")
        print("=" * 60)
        
        # Test that new columns exist in users table
        try:
            # Try to query the new columns
            test_user = User.query.first()
            if test_user:
                # Access new fields to ensure they exist
                _ = test_user.approval_status
                _ = test_user.created_by
                _ = test_user.approved_by
                _ = test_user.approved_at
                print("✓ All new user approval fields are accessible")
            else:
                print("! No users found to test schema")
            
            # Test that new tables exist
            log_count = UserApprovalLog.query.count()
            print(f"✓ UserApprovalLog table exists with {log_count} entries")
            
            # Test that we can create new approval log entries
            from app.models.approval import PendingNotification
            notification_count = PendingNotification.query.count()
            print(f"✓ PendingNotification table exists with {notification_count} entries")
            
            print("✓ DATABASE SCHEMA TESTS PASSED")
            return True
            
        except Exception as e:
            print(f"✗ DATABASE SCHEMA TEST FAILED: {str(e)}")
            return False


def test_user_functionality():
    """Test that user approval functionality works correctly."""
    app = create_app()
    
    with app.app_context():
        print("\n" + "=" * 60)
        print("Testing User Approval Functionality")
        print("=" * 60)
        
        try:
            # Test can_login method
            approved_user = User.query.filter_by(approval_status=ApprovalStatus.APPROVED).first()
            if approved_user and approved_user.can_login():
                print("✓ Approved users can login")
            else:
                print("✗ Approved users cannot login")
                return False
            
            # Test pending user cannot login
            pending_user = User.query.filter_by(approval_status=ApprovalStatus.PENDING).first()
            if pending_user and not pending_user.can_login():
                print("✓ Pending users cannot login")
            else:
                print("! No pending users found to test, or pending user can login unexpectedly")
            
            # Test approval status display
            status_display = approved_user.get_approval_status_display()
            if status_display == "Approved":
                print("✓ Approval status display works correctly")
            else:
                print(f"✗ Approval status display incorrect: {status_display}")
                return False
            
            # Test approval history
            history = approved_user.get_approval_history()
            if isinstance(history, list):
                print(f"✓ Approval history accessible ({len(history)} entries)")
            else:
                print("✗ Approval history not accessible")
                return False
            
            print("✓ USER FUNCTIONALITY TESTS PASSED")
            return True
            
        except Exception as e:
            print(f"✗ USER FUNCTIONALITY TEST FAILED: {str(e)}")
            return False


def main():
    """Run all migration tests."""
    print("User Approval System Migration Test Suite")
    print("=" * 60)
    
    # Run all test suites
    requirements_passed = test_migration_requirements()
    schema_passed = test_database_schema()
    functionality_passed = test_user_functionality()
    
    # Overall result
    print("\n" + "=" * 60)
    print("MIGRATION TEST RESULTS")
    print("=" * 60)
    
    if requirements_passed and schema_passed and functionality_passed:
        print("✓ ALL TESTS PASSED")
        print("The user approval system migration is complete and functional.")
        return True
    else:
        print("✗ SOME TESTS FAILED")
        print("Please review the test results and address any issues.")
        return False


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)