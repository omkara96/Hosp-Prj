#!/usr/bin/env python3
"""
Fix appointment foreign key constraint to point to patients_new table.
"""

import sys
import os
from app import create_app, db

def fix_appointment_foreign_key():
    """Fix the foreign key constraint in appointments table."""
    app = create_app()
    
    with app.app_context():
        print("Fixing appointment foreign key constraint...")
        
        try:
            # Get current constraint name
            with db.engine.connect() as connection:
                result = connection.execute(db.text("""
                    SELECT CONSTRAINT_NAME 
                    FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE 
                    WHERE TABLE_SCHEMA = DATABASE() 
                    AND TABLE_NAME = 'appointments' 
                    AND COLUMN_NAME = 'patient_id' 
                    AND REFERENCED_TABLE_NAME = 'patients'
                """)).fetchone()
                
                if result:
                    constraint_name = result[0]
                    print(f"Found existing constraint: {constraint_name}")
                    
                    # Drop the old constraint
                    connection.execute(db.text(f"ALTER TABLE appointments DROP FOREIGN KEY `{constraint_name}`"))
                    connection.commit()
                    print("Dropped old foreign key constraint")
                else:
                    print("No old foreign key constraint found")
                
                # Add new constraint pointing to patients_new
                connection.execute(db.text("""
                    ALTER TABLE appointments 
                    ADD CONSTRAINT fk_appointments_patient_new 
                    FOREIGN KEY (patient_id) REFERENCES patients_new(id) 
                    ON DELETE CASCADE ON UPDATE CASCADE
                """))
                connection.commit()
                print("Added new foreign key constraint to patients_new")
            
            print("✅ Foreign key constraint updated successfully!")
            return True
            
        except Exception as e:
            print(f"❌ Error updating foreign key: {e}")
            return False

if __name__ == '__main__':
    success = fix_appointment_foreign_key()
    if not success:
        sys.exit(1)