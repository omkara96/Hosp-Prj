"""
Patient Data Migration Utilities

This module provides utilities for migrating patient data from the user-patient
relationship model to the standalone patient model.
"""

import logging
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app import db
from app.models.user import User, UserRole
from app.models.patient import StandalonePatient, Gender

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PatientMigrationError(Exception):
    """Custom exception for patient migration errors."""
    pass


class PatientDataMigrator:
    """Handles the migration of patient data from user-patient relationships to standalone patients."""
    
    def __init__(self):
        self.patient_id_mapping: Dict[int, int] = {}
        self.migration_log: List[str] = []
    
    def log_message(self, message: str):
        """Log a message to both logger and internal log."""
        logger.info(message)
        self.migration_log.append(f"{datetime.now()}: {message}")
    
    def extract_patient_data(self) -> List[Dict]:
        """Extract patient data from existing user-patient relationships."""
        try:
            # Query to get all patients with their user data
            query = text("""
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
            
            result = db.session.execute(query)
            patients_data = []
            
            for row in result:
                patients_data.append({
                    'old_patient_id': row.old_patient_id,
                    'user_id': row.user_id,
                    'username': row.username,
                    'email': row.email,
                    'date_of_birth': row.date_of_birth,
                    'gender': row.gender,
                    'phone': row.phone,
                    'address': row.address,
                    'emergency_contact': row.emergency_contact,
                    'medical_history': row.medical_history,
                    'created_at': row.created_at
                })
            
            self.log_message(f"Extracted {len(patients_data)} patients for migration")
            return patients_data
            
        except SQLAlchemyError as e:
            raise PatientMigrationError(f"Failed to extract patient data: {str(e)}")
    
    def parse_patient_name(self, username: str, patient_id: int) -> Tuple[str, str]:
        """Parse first and last name from username."""
        if not username:
            return f"Patient{patient_id}", "Unknown"
        
        # Try to split username into first and last name
        name_parts = username.strip().split()
        if len(name_parts) >= 2:
            first_name = name_parts[0]
            last_name = " ".join(name_parts[1:])
        else:
            first_name = username
            last_name = "Unknown"
        
        # Ensure length limits
        first_name = first_name[:50]
        last_name = last_name[:50]
        
        return first_name, last_name
    
    def normalize_gender(self, gender: Optional[str]) -> Gender:
        """Normalize gender value to Gender enum."""
        if not gender:
            return Gender.OTHER
        
        gender_upper = gender.upper()
        if gender_upper == 'MALE':
            return Gender.MALE
        elif gender_upper == 'FEMALE':
            return Gender.FEMALE
        else:
            return Gender.OTHER
    
    def create_standalone_patients(self, patients_data: List[Dict]) -> Dict[int, int]:
        """Create standalone patient records and return mapping of old ID to new ID."""
        patient_id_mapping = {}
        
        try:
            for i, patient_data in enumerate(patients_data, 1):
                # Generate patient_id in P001, P002 format
                patient_id = f"P{i:03d}"
                
                # Parse names
                first_name, last_name = self.parse_patient_name(
                    patient_data['username'], 
                    patient_data['old_patient_id']
                )
                
                # Normalize gender
                gender = self.normalize_gender(patient_data['gender'])
                
                # Create new standalone patient
                new_patient = StandalonePatient(
                    patient_id=patient_id,
                    first_name=first_name,
                    last_name=last_name,
                    email=patient_data['email'],
                    phone=patient_data['phone'] or '',
                    address=patient_data['address'],
                    date_of_birth=patient_data['date_of_birth'],
                    gender=gender,
                    emergency_contact=patient_data['emergency_contact'],
                    medical_history=patient_data['medical_history'],
                    created_at=patient_data['created_at'] or datetime.utcnow()
                )
                
                db.session.add(new_patient)
                db.session.flush()  # Get the ID without committing
                
                # Store mapping
                patient_id_mapping[patient_data['old_patient_id']] = new_patient.id
                
                self.log_message(f"Created standalone patient: {patient_data['username']} -> {patient_id} (ID: {new_patient.id})")
            
            # Commit all patient creations
            db.session.commit()
            self.log_message(f"Successfully created {len(patient_id_mapping)} standalone patients")
            
            return patient_id_mapping
            
        except SQLAlchemyError as e:
            db.session.rollback()
            raise PatientMigrationError(f"Failed to create standalone patients: {str(e)}")
    
    def update_appointments(self, patient_id_mapping: Dict[int, int]) -> int:
        """Update appointments to reference new patient IDs."""
        total_updated = 0
        
        try:
            for old_id, new_id in patient_id_mapping.items():
                query = text("""
                    UPDATE appointments 
                    SET patient_id = :new_id 
                    WHERE patient_id = :old_id
                """)
                result = db.session.execute(query, {'old_id': old_id, 'new_id': new_id})
                if result.rowcount > 0:
                    total_updated += result.rowcount
                    self.log_message(f"Updated {result.rowcount} appointments for patient {old_id} -> {new_id}")
            
            db.session.commit()
            self.log_message(f"Successfully updated {total_updated} appointment records")
            return total_updated
            
        except SQLAlchemyError as e:
            db.session.rollback()
            raise PatientMigrationError(f"Failed to update appointments: {str(e)}")
    
    def update_medical_records(self, patient_id_mapping: Dict[int, int]) -> int:
        """Update medical records to reference new patient IDs."""
        total_updated = 0
        
        try:
            for old_id, new_id in patient_id_mapping.items():
                query = text("""
                    UPDATE medical_records 
                    SET patient_id = :new_id 
                    WHERE patient_id = :old_id
                """)
                result = db.session.execute(query, {'old_id': old_id, 'new_id': new_id})
                if result.rowcount > 0:
                    total_updated += result.rowcount
                    self.log_message(f"Updated {result.rowcount} medical records for patient {old_id} -> {new_id}")
            
            db.session.commit()
            self.log_message(f"Successfully updated {total_updated} medical records")
            return total_updated
            
        except SQLAlchemyError as e:
            db.session.rollback()
            raise PatientMigrationError(f"Failed to update medical records: {str(e)}")
    
    def update_billing_records(self, patient_id_mapping: Dict[int, int]) -> int:
        """Update patient billing records to reference new patient IDs."""
        total_updated = 0
        
        try:
            for old_id, new_id in patient_id_mapping.items():
                query = text("""
                    UPDATE patient_billing 
                    SET patient_id = :new_id 
                    WHERE patient_id = :old_id
                """)
                result = db.session.execute(query, {'old_id': old_id, 'new_id': new_id})
                if result.rowcount > 0:
                    total_updated += result.rowcount
                    self.log_message(f"Updated {result.rowcount} billing records for patient {old_id} -> {new_id}")
            
            db.session.commit()
            self.log_message(f"Successfully updated {total_updated} billing records")
            return total_updated
            
        except SQLAlchemyError as e:
            db.session.rollback()
            raise PatientMigrationError(f"Failed to update billing records: {str(e)}")
    
    def update_medical_documents(self, patient_id_mapping: Dict[int, int]) -> int:
        """Update medical documents to reference new patient IDs."""
        total_updated = 0
        
        try:
            for old_id, new_id in patient_id_mapping.items():
                query = text("""
                    UPDATE medical_documents 
                    SET patient_id = :new_id 
                    WHERE patient_id = :old_id
                """)
                result = db.session.execute(query, {'old_id': old_id, 'new_id': new_id})
                if result.rowcount > 0:
                    total_updated += result.rowcount
                    self.log_message(f"Updated {result.rowcount} medical documents for patient {old_id} -> {new_id}")
            
            db.session.commit()
            self.log_message(f"Successfully updated {total_updated} medical documents")
            return total_updated
            
        except SQLAlchemyError as e:
            db.session.rollback()
            raise PatientMigrationError(f"Failed to update medical documents: {str(e)}")
    
    def disable_patient_users(self) -> int:
        """Disable patient user accounts."""
        try:
            query = text("""
                UPDATE users 
                SET is_active = FALSE, 
                    approval_status = 'REJECTED',
                    updated_at = :updated_at
                WHERE role = 'PATIENT'
            """)
            result = db.session.execute(query, {'updated_at': datetime.utcnow()})
            db.session.commit()
            
            disabled_count = result.rowcount
            self.log_message(f"Disabled {disabled_count} patient user accounts")
            return disabled_count
            
        except SQLAlchemyError as e:
            db.session.rollback()
            raise PatientMigrationError(f"Failed to disable patient users: {str(e)}")
    
    def perform_full_migration(self) -> Dict[str, int]:
        """Perform the complete patient data migration."""
        self.log_message("Starting complete patient data migration...")
        
        try:
            # Step 1: Extract patient data
            patients_data = self.extract_patient_data()
            if not patients_data:
                self.log_message("No patients found to migrate")
                return {'patients_migrated': 0}
            
            # Step 2: Create standalone patients
            patient_id_mapping = self.create_standalone_patients(patients_data)
            self.patient_id_mapping = patient_id_mapping
            
            # Step 3: Update all relationships
            appointments_updated = self.update_appointments(patient_id_mapping)
            medical_records_updated = self.update_medical_records(patient_id_mapping)
            billing_updated = self.update_billing_records(patient_id_mapping)
            documents_updated = self.update_medical_documents(patient_id_mapping)
            
            # Step 4: Disable patient user accounts
            users_disabled = self.disable_patient_users()
            
            self.log_message("Patient data migration completed successfully!")
            
            return {
                'patients_migrated': len(patient_id_mapping),
                'appointments_updated': appointments_updated,
                'medical_records_updated': medical_records_updated,
                'billing_records_updated': billing_updated,
                'medical_documents_updated': documents_updated,
                'users_disabled': users_disabled
            }
            
        except Exception as e:
            self.log_message(f"Migration failed: {str(e)}")
            raise PatientMigrationError(f"Complete migration failed: {str(e)}")
    
    def get_migration_log(self) -> List[str]:
        """Get the migration log."""
        return self.migration_log
    
    def validate_migration(self) -> Dict[str, bool]:
        """Validate that the migration was successful."""
        validation_results = {}
        
        try:
            # Check if standalone patients were created
            standalone_count = db.session.execute(text("SELECT COUNT(*) FROM patients_new")).scalar()
            validation_results['standalone_patients_created'] = standalone_count > 0
            
            # Check if patient users were disabled
            active_patient_users = db.session.execute(text("""
                SELECT COUNT(*) FROM users 
                WHERE role = 'PATIENT' AND is_active = TRUE
            """)).scalar()
            validation_results['patient_users_disabled'] = active_patient_users == 0
            
            # Check if appointments reference new patient IDs
            orphaned_appointments = db.session.execute(text("""
                SELECT COUNT(*) FROM appointments a
                LEFT JOIN patients_new p ON a.patient_id = p.id
                WHERE p.id IS NULL
            """)).scalar()
            validation_results['appointments_properly_linked'] = orphaned_appointments == 0
            
            # Check if medical records reference new patient IDs
            orphaned_medical = db.session.execute(text("""
                SELECT COUNT(*) FROM medical_records mr
                LEFT JOIN patients_new p ON mr.patient_id = p.id
                WHERE p.id IS NULL
            """)).scalar()
            validation_results['medical_records_properly_linked'] = orphaned_medical == 0
            
            # Check if billing records reference new patient IDs
            orphaned_billing = db.session.execute(text("""
                SELECT COUNT(*) FROM patient_billing pb
                LEFT JOIN patients_new p ON pb.patient_id = p.id
                WHERE p.id IS NULL
            """)).scalar()
            validation_results['billing_records_properly_linked'] = orphaned_billing == 0
            
            self.log_message(f"Migration validation completed: {validation_results}")
            return validation_results
            
        except SQLAlchemyError as e:
            self.log_message(f"Migration validation failed: {str(e)}")
            return {'validation_error': True}


def run_patient_migration():
    """Convenience function to run the patient migration."""
    migrator = PatientDataMigrator()
    
    try:
        results = migrator.perform_full_migration()
        
        print("\n" + "="*50)
        print("PATIENT MIGRATION COMPLETED")
        print("="*50)
        for key, value in results.items():
            print(f"{key.replace('_', ' ').title()}: {value}")
        
        print("\nValidating migration...")
        validation = migrator.validate_migration()
        
        print("\nValidation Results:")
        for key, value in validation.items():
            status = "✓ PASS" if value else "✗ FAIL"
            print(f"{key.replace('_', ' ').title()}: {status}")
        
        print("\nMigration Log:")
        for log_entry in migrator.get_migration_log():
            print(f"  {log_entry}")
        
        return results, validation
        
    except PatientMigrationError as e:
        print(f"\nMigration failed: {str(e)}")
        print("\nMigration Log:")
        for log_entry in migrator.get_migration_log():
            print(f"  {log_entry}")
        raise


if __name__ == "__main__":
    # Allow running this script directly for testing
    from app import create_app
    
    app = create_app()
    with app.app_context():
        run_patient_migration()