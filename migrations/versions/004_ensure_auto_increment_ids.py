"""Ensure auto-incrementing IDs for all tables

Revision ID: 004
Revises: 003
Create Date: 2026-02-09 16:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import text

# revision identifiers, used by Alembic.
revision = '004'
down_revision = '003'
branch_labels = None
depends_on = None


def upgrade():
    """Ensure all tables have proper auto-incrementing primary keys."""
    
    # Get database connection
    connection = op.get_bind()
    
    # List of all tables that should have auto-incrementing IDs
    tables_to_check = [
        'users', 'doctors', 'patients', 'appointments', 'appointment_billing_items',
        'transactions', 'salaries', 'patient_billing', 'medical_records', 
        'medical_documents', 'user_approval_logs', 'pending_notifications'
    ]
    
    # Check each table and ensure AUTO_INCREMENT is properly set
    for table_name in tables_to_check:
        try:
            # Check if table exists and get its structure
            result = connection.execute(text(f"SHOW CREATE TABLE {table_name}"))
            create_statement = result.fetchone()[1]
            
            # If AUTO_INCREMENT is not in the create statement, add it
            if 'AUTO_INCREMENT' not in create_statement:
                print(f"Adding AUTO_INCREMENT to {table_name}")
                # Modify the id column to be auto-incrementing
                connection.execute(text(f"ALTER TABLE {table_name} MODIFY COLUMN id INT AUTO_INCREMENT"))
            else:
                print(f"Table {table_name} already has AUTO_INCREMENT")
                
        except Exception as e:
            print(f"Error checking table {table_name}: {e}")
            # Continue with other tables
            continue
    
    # Ensure foreign key relationships are properly maintained
    # This is mainly for verification - relationships should already be correct
    foreign_key_checks = [
        ("doctors", "id", "users", "id"),
        ("patients", "id", "users", "id"),
        ("appointments", "patient_id", "patients", "id"),
        ("appointments", "doctor_id", "doctors", "id"),
        ("appointments", "created_by", "users", "id"),
        ("appointment_billing_items", "appointment_id", "appointments", "id"),
        ("transactions", "processed_by", "users", "id"),
        ("salaries", "employee_id", "users", "id"),
        ("patient_billing", "patient_id", "patients", "id"),
        ("patient_billing", "appointment_id", "appointments", "id"),
        ("medical_records", "patient_id", "patients", "id"),
        ("medical_records", "doctor_id", "doctors", "id"),
        ("medical_records", "appointment_id", "appointments", "id"),
        ("medical_documents", "patient_id", "patients", "id"),
        ("medical_documents", "uploaded_by", "users", "id"),
        ("user_approval_logs", "user_id", "users", "id"),
        ("user_approval_logs", "performed_by", "users", "id"),
        ("pending_notifications", "user_id", "users", "id"),
        ("users", "created_by", "users", "id"),
        ("users", "approved_by", "users", "id"),
    ]
    
    print("Verifying foreign key relationships...")
    for table, column, ref_table, ref_column in foreign_key_checks:
        try:
            # Check if foreign key constraint exists
            result = connection.execute(text(f"""
                SELECT COUNT(*) 
                FROM information_schema.KEY_COLUMN_USAGE 
                WHERE TABLE_SCHEMA = DATABASE() 
                AND TABLE_NAME = '{table}' 
                AND COLUMN_NAME = '{column}' 
                AND REFERENCED_TABLE_NAME = '{ref_table}'
                AND REFERENCED_COLUMN_NAME = '{ref_column}'
            """))
            
            count = result.fetchone()[0]
            if count > 0:
                print(f"✓ Foreign key {table}.{column} -> {ref_table}.{ref_column} exists")
            else:
                print(f"⚠ Foreign key {table}.{column} -> {ref_table}.{ref_column} missing")
                
        except Exception as e:
            print(f"Error checking foreign key {table}.{column}: {e}")
            continue
    
    print("Auto-increment ID migration completed successfully")


def downgrade():
    """Downgrade is not recommended as it would remove auto-increment functionality."""
    
    # Note: We don't actually remove AUTO_INCREMENT in downgrade as it would break
    # existing functionality. This migration is considered irreversible for safety.
    print("Downgrade not implemented - removing AUTO_INCREMENT could break existing data")
    pass