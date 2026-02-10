"""Migrate patient data from user-patient relationships to standalone patients

Revision ID: 007_migrate_patient_data
Revises: 006_create_standalone_patient_model
Create Date: 2026-02-09 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import text
from datetime import datetime

# revision identifiers, used by Alembic.
revision = '007_migrate_patient_data'
down_revision = '006_create_standalone_patient_model'
branch_labels = None
depends_on = None


def upgrade():
    """Migrate patient data from user-patient relationships to standalone patients."""
    
    print("Starting patient data migration using PatientDataMigrator...")
    
    # Import here to avoid circular imports during migration
    import sys
    import os
    
    # Add the app directory to the Python path for migration context
    migration_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if migration_dir not in sys.path:
        sys.path.insert(0, migration_dir)
    
    try:
        from app.utils.patient_migration import PatientDataMigrator, PatientMigrationError
        
        # Create migrator instance
        migrator = PatientDataMigrator()
        
        # Run the migration
        results = migrator.perform_full_migration()
        
        print("\nMigration completed successfully!")
        print("Results:")
        for key, value in results.items():
            print(f"  {key.replace('_', ' ').title()}: {value}")
        
        # Run validation
        print("\nValidating migration...")
        validation = migrator.validate_migration()
        
        print("Validation Results:")
        for key, value in validation.items():
            if key == 'validation_error':
                print(f"  ✗ VALIDATION ERROR OCCURRED")
            else:
                status = "✓ PASS" if value else "✗ FAIL"
                print(f"  {status} {key.replace('_', ' ').title()}")
        
        print("\nMigration log:")
        for log_entry in migrator.get_migration_log():
            print(f"  {log_entry}")
            
    except ImportError as e:
        print(f"Failed to import migration utilities: {str(e)}")
        print("Falling back to direct SQL migration...")
        
        # Fallback to direct SQL implementation
        _fallback_migration()
        
    except Exception as e:
        print(f"Migration failed: {str(e)}")
        raise


def _fallback_migration():
    """Fallback migration using direct SQL queries."""
    connection = op.get_bind()
    
    print("Running fallback SQL migration...")
    
    # Extract patient data
    patient_query = text("""
        SELECT 
            p.id as old_patient_id,
            u.id as user_id,
            u.username,
            u.email,
            p.date_of_birth,
            p.gender,
            p.phone,
            p.address,
            p.emergency_contact,
            p.medical_history,
            u.created_at
        FROM patients p
        JOIN users u ON p.id = u.id
        WHERE u.role = 'PATIENT' AND u.is_active = TRUE
        ORDER BY p.id
    """)
    
    patients_data = connection.execute(patient_query).fetchall()
    print(f"Found {len(patients_data)} patients to migrate")
    
    if not patients_data:
        print("No patients found to migrate")
        return
    
    patient_id_mapping = {}
    
    # Create standalone patients
    for i, patient in enumerate(patients_data, 1):
        patient_id = f"P{i:03d}"
        
        # Parse names from username
        username = patient.username or f"Patient{i}"
        name_parts = username.split()
        if len(name_parts) >= 2:
            first_name = name_parts[0][:50]
            last_name = " ".join(name_parts[1:])[:50]
        else:
            first_name = username[:50]
            last_name = "Unknown"
        
        # Handle gender
        gender = patient.gender
        if gender and gender.upper() in ['MALE', 'FEMALE', 'OTHER']:
            gender = gender.upper()
        else:
            gender = 'OTHER'
        
        # Insert into patients_new table
        insert_query = text("""
            INSERT INTO patients_new (
                patient_id, first_name, last_name, email, phone, address,
                date_of_birth, gender, emergency_contact, medical_history,
                created_at, updated_at
            ) VALUES (
                :patient_id, :first_name, :last_name, :email, :phone, :address,
                :date_of_birth, :gender, :emergency_contact, :medical_history,
                :created_at, :updated_at
            )
        """)
        
        connection.execute(insert_query, {
            'patient_id': patient_id,
            'first_name': first_name,
            'last_name': last_name,
            'email': patient.email,
            'phone': patient.phone or '',
            'address': patient.address,
            'date_of_birth': patient.date_of_birth,
            'gender': gender,
            'emergency_contact': patient.emergency_contact,
            'medical_history': patient.medical_history,
            'created_at': patient.created_at or datetime.utcnow(),
            'updated_at': datetime.utcnow()
        })
        
        # Get the new patient ID
        new_patient_id = connection.execute(text("SELECT LAST_INSERT_ID()")).scalar()
        patient_id_mapping[patient.old_patient_id] = new_patient_id
        
        print(f"Migrated patient {patient.username} -> {patient_id} (ID: {new_patient_id})")
    
    # Update relationships
    for old_id, new_id in patient_id_mapping.items():
        # Update appointments
        connection.execute(text("UPDATE appointments SET patient_id = :new_id WHERE patient_id = :old_id"), 
                         {'old_id': old_id, 'new_id': new_id})
        
        # Update medical records
        connection.execute(text("UPDATE medical_records SET patient_id = :new_id WHERE patient_id = :old_id"), 
                         {'old_id': old_id, 'new_id': new_id})
        
        # Update billing records
        connection.execute(text("UPDATE patient_billing SET patient_id = :new_id WHERE patient_id = :old_id"), 
                         {'old_id': old_id, 'new_id': new_id})
        
        # Update medical documents
        connection.execute(text("UPDATE medical_documents SET patient_id = :new_id WHERE patient_id = :old_id"), 
                         {'old_id': old_id, 'new_id': new_id})
    
    # Disable patient user accounts
    result = connection.execute(text("""
        UPDATE users 
        SET is_active = FALSE, 
            approval_status = 'REJECTED',
            updated_at = :updated_at
        WHERE role = 'PATIENT'
    """), {'updated_at': datetime.utcnow()})
    
    print(f"Disabled {result.rowcount} patient user accounts")
    print("Fallback migration completed successfully!")


def downgrade():
    """Rollback patient data migration."""
    
    connection = op.get_bind()
    
    print("Rolling back patient data migration...")
    
    # Step 1: Get mapping of new patient IDs to old patient IDs
    print("Step 1: Getting patient ID mappings...")
    
    # This is complex to rollback perfectly, so we'll do a basic rollback
    # In a production environment, you'd want to store the mapping during upgrade
    
    # Step 2: Re-enable patient user accounts
    print("Step 2: Re-enabling patient user accounts...")
    enable_users = text("""
        UPDATE users 
        SET is_active = TRUE, 
            approval_status = 'APPROVED',
            updated_at = :updated_at
        WHERE role = 'PATIENT'
    """)
    result = connection.execute(enable_users, {'updated_at': datetime.utcnow()})
    print(f"Re-enabled {result.rowcount} patient user accounts")
    
    # Step 3: Clear the new patients table
    print("Step 3: Clearing standalone patients table...")
    connection.execute(text("DELETE FROM patients_new"))
    
    print("Rollback completed. Note: Relationship updates cannot be perfectly restored.")
    print("Manual intervention may be required to fully restore the previous state.")