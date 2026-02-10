#!/usr/bin/env python3
"""
MariaDB Setup Script

This script creates the necessary databases for the Hospital Management System
and verifies the connection.
"""

import pymysql
import sys
import click

def create_databases():
    """Create the development and production databases."""
    try:
        # Connect to MariaDB server
        connection = pymysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password='root',
            charset='utf8mb4'
        )
        
        cursor = connection.cursor()
        
        # Create development database
        cursor.execute("CREATE DATABASE IF NOT EXISTS hospital_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print("✅ Created database: hospital_dev")
        
        # Create production database
        cursor.execute("CREATE DATABASE IF NOT EXISTS hospital_prod CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print("✅ Created database: hospital_prod")
        
        # Create test database
        cursor.execute("CREATE DATABASE IF NOT EXISTS hospital_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        print("✅ Created database: hospital_test")
        
        # Show databases
        cursor.execute("SHOW DATABASES LIKE 'hospital_%'")
        databases = cursor.fetchall()
        
        print("\n📊 Available databases:")
        for db in databases:
            print(f"   - {db[0]}")
        
        cursor.close()
        connection.close()
        
        return True
        
    except pymysql.Error as e:
        print(f"❌ MariaDB Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def test_connection():
    """Test connection to the development database."""
    try:
        connection = pymysql.connect(
            host='localhost',
            port=3306,
            user='root',
            password='root',
            database='hospital_dev',
            charset='utf8mb4'
        )
        
        cursor = connection.cursor()
        cursor.execute("SELECT VERSION()")
        version = cursor.fetchone()
        
        print(f"✅ Connected to MariaDB version: {version[0]}")
        
        cursor.close()
        connection.close()
        
        return True
        
    except pymysql.Error as e:
        print(f"❌ Connection failed: {e}")
        return False

def show_connection_info():
    """Show connection information for HeidiSQL."""
    print("\n🔧 HeidiSQL Connection Settings:")
    print("=" * 40)
    print("Network type: MariaDB or MySQL (TCP/IP)")
    print("Hostname / IP: localhost")
    print("User: root")
    print("Password: root")
    print("Port: 3306")
    print("Databases: hospital_dev, hospital_prod, hospital_test")
    print("\n💡 After connecting, you can browse all tables and data!")

@click.command()
@click.option('--test-only', is_flag=True, help='Only test connection, do not create databases')
def main(test_only):
    """Setup MariaDB databases for Hospital Management System."""
    print("🏥 Hospital Management System - MariaDB Setup")
    print("=" * 50)
    
    if test_only:
        print("Testing connection to MariaDB...")
        if test_connection():
            show_connection_info()
        return
    
    print("Creating databases...")
    if create_databases():
        print("\n✅ Database setup completed successfully!")
        
        if test_connection():
            show_connection_info()
            
            print("\n🚀 Next steps:")
            print("1. Install dependencies: pip install -r requirements.txt")
            print("2. Initialize database: python manage_db.py setup")
            print("3. Start the application: python run.py")
            print("4. Open HeidiSQL and connect using the settings above")
        else:
            print("⚠️  Database created but connection test failed")
    else:
        print("❌ Database setup failed!")
        print("\n🔧 Troubleshooting:")
        print("1. Make sure MariaDB is running on localhost:3306")
        print("2. Verify root user credentials (username: root, password: root)")
        print("3. Check if PyMySQL is installed: pip install PyMySQL")

if __name__ == '__main__':
    main()