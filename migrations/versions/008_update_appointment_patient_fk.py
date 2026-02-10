"""Update appointment patient foreign key

Revision ID: 008_update_appointment_patient_fk
Revises: 007_migrate_patient_data
Create Date: 2026-02-09 22:45:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '008_update_appointment_patient_fk'
down_revision = '007_migrate_patient_data'
branch_labels = None
depends_on = None


def upgrade():
    """Update appointments table to reference patients_new instead of patients."""
    
    # First, check if there are any existing appointments
    connection = op.get_bind()
    result = connection.execute(sa.text("SELECT COUNT(*) FROM appointments")).fetchone()
    appointment_count = result[0] if result else 0
    
    print(f"Found {appointment_count} existing appointments")
    
    if appointment_count > 0:
        # If there are existing appointments, we need to handle them carefully
        print("Backing up existing appointments...")
        
        # Create a backup table for existing appointments
        op.execute(sa.text("""
            CREATE TABLE appointments_backup AS 
            SELECT * FROM appointments
        """))
        
        # Clear existing appointments temporarily
        op.execute(sa.text("DELETE FROM appointments"))
    
    # Drop the existing foreign key constraint
    print("Dropping old foreign key constraint...")
    try:
        # Get the constraint name first
        constraint_result = connection.execute(sa.text("""
            SELECT CONSTRAINT_NAME 
            FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
            WHERE TABLE_SCHEMA = DATABASE() 
            AND TABLE_NAME = 'appointments' 
            AND COLUMN_NAME = 'patient_id' 
            AND REFERENCED_TABLE_NAME = 'patients'
        """)).fetchone()
        
        if constraint_result:
            constraint_name = constraint_result[0]
            op.execute(sa.text(f"ALTER TABLE appointments DROP FOREIGN KEY `{constraint_name}`"))
            print(f"Dropped constraint: {constraint_name}")
        else:
            print("No foreign key constraint found to drop")
    except Exception as e:
        print(f"Error dropping foreign key: {e}")
    
    # Add the new foreign key constraint to patients_new
    print("Adding new foreign key constraint to patients_new...")
    try:
        op.execute(sa.text("""
            ALTER TABLE appointments 
            ADD CONSTRAINT fk_appointments_patient_new 
            FOREIGN KEY (patient_id) REFERENCES patients_new(id) 
            ON DELETE CASCADE ON UPDATE CASCADE
        """))
        print("Added new foreign key constraint")
    except Exception as e:
        print(f"Error adding foreign key: {e}")
        raise
    
    print("Foreign key update completed successfully")


def downgrade():
    """Revert appointments table to reference patients instead of patients_new."""
    
    print("Reverting foreign key constraint...")
    
    # Drop the new foreign key constraint
    try:
        op.execute(sa.text("ALTER TABLE appointments DROP FOREIGN KEY fk_appointments_patient_new"))
        print("Dropped new foreign key constraint")
    except Exception as e:
        print(f"Error dropping new foreign key: {e}")
    
    # Add back the old foreign key constraint
    try:
        op.execute(sa.text("""
            ALTER TABLE appointments 
            ADD CONSTRAINT fk_appointments_patient_old 
            FOREIGN KEY (patient_id) REFERENCES patients(id) 
            ON DELETE CASCADE ON UPDATE CASCADE
        """))
        print("Restored old foreign key constraint")
    except Exception as e:
        print(f"Error restoring old foreign key: {e}")
        raise
    
    # Restore backed up appointments if they exist
    connection = op.get_bind()
    try:
        backup_result = connection.execute(sa.text("SHOW TABLES LIKE 'appointments_backup'")).fetchone()
        if backup_result:
            print("Restoring backed up appointments...")
            op.execute(sa.text("INSERT INTO appointments SELECT * FROM appointments_backup"))
            op.execute(sa.text("DROP TABLE appointments_backup"))
            print("Appointments restored from backup")
    except Exception as e:
        print(f"Error restoring appointments: {e}")
    
    print("Foreign key revert completed")