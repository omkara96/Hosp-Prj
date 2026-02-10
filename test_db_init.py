#!/usr/bin/env python3
"""
Test Database Initialization

This script tests the database initialization and seeding functionality
without requiring a full Flask environment setup.
"""

import os
import sys
import tempfile
from datetime import datetime

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_database_init():
    """Test database initialization functionality."""
    print("🧪 Testing Database Initialization with MariaDB")
    print("=" * 50)
    
    try:
        # Configure test environment
        test_config = {
            'TESTING': True,
            'SQLALCHEMY_DATABASE_URI': 'mysql+pymysql://root:root@localhost:3306/hospital_test',
            'WTF_CSRF_ENABLED': False,
            'SECRET_KEY': 'test-secret-key'
        }
        
        # Import Flask app and create test instance
        from app import create_app, db
        app = create_app(test_config)
        
        with app.app_context():
            # Test database initialization
            from app.utils.database_init import (
                init_database, 
                create_admin_user, 
                seed_sample_data,
                get_database_info,
                check_database_health
            )
            
            print("1. Testing database schema initialization...")
            if init_database():
                print("   ✅ Database schema initialized successfully")
            else:
                print("   ❌ Database schema initialization failed")
                return False
            
            print("2. Testing admin user creation...")
            success, user, message = create_admin_user()
            if success:
                print(f"   ✅ Admin user created: {message}")
            else:
                print(f"   ❌ Admin user creation failed: {message}")
                return False
            
            print("3. Testing database health check...")
            health = check_database_health()
            if health['database_connected'] and health['admin_user_exists']:
                print("   ✅ Database health check passed")
            else:
                print("   ❌ Database health check failed")
                return False
            
            print("4. Testing sample data seeding...")
            if seed_sample_data():
                print("   ✅ Sample data seeded successfully")
            else:
                print("   ❌ Sample data seeding failed")
                return False
            
            print("5. Testing database information...")
            info = get_database_info()
            print(f"   📊 Database contains:")
            print(f"      - Users: {info.get('users', 0)}")
            print(f"      - Doctors: {info.get('doctors', 0)}")
            print(f"      - Patients: {info.get('patients', 0)}")
            print(f"      - Appointments: {info.get('appointments', 0)}")
            print(f"      - Transactions: {info.get('transactions', 0)}")
            
            if info.get('users', 0) > 0:
                print("   ✅ Database information retrieved successfully")
            else:
                print("   ❌ Database appears to be empty")
                return False
        
        print("\n🎉 All tests passed! Database initialization system is working correctly with MariaDB.")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_database_init()
    sys.exit(0 if success else 1)