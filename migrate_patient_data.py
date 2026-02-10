#!/usr/bin/env python3
"""
Patient Data Migration Script

This script migrates patient data from the user-patient relationship model
to the standalone patient model as part of the patient management restructure.

Usage:
    python migrate_patient_data.py [--dry-run] [--backup]

Options:
    --dry-run    Show what would be migrated without making changes
    --backup     Create a database backup before migration
    --validate   Only run validation checks
"""

import argparse
import sys
import os
from datetime import datetime
from pathlib import Path

# Add the app directory to the Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.utils.patient_migration import PatientDataMigrator, PatientMigrationError
from sqlalchemy import text


def create_backup():
    """Create a database backup before migration."""
    try:
        backup_dir = Path("backups")
        backup_dir.mkdir(exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = backup_dir / f"hospital_db_backup_{timestamp}.sql"
        
        # For SQLite database
        import shutil
        db_file = "hospital_dev.db"
        if os.path.exists(db_file):
            shutil.copy2(db_file, backup_dir / f"hospital_dev_backup_{timestamp}.db")
            print(f"Database backup created: {backup_dir / f'hospital_dev_backup_{timestamp}.db'}")
            return True
        else:
            print("Database file not found for backup")
            return False
            
    except Exception as e:
        print(f"Failed to create backup: {str(e)}")
        return False


def dry_run_migration():
    """Show what would be migrated without making changes."""
    print("DRY RUN MODE - No changes will be made")
    print("="*50)
    
    migrator = PatientDataMigrator()
    
    try:
        # Extract patient data to see what would be migrated
        patients_data = migrator.extract_patient_data()
        
        if not patients_data:
            print("No patients found to migrate")
            return
        
        print(f"Found {len(patients_data)} patients that would be migrated:")
        print()
        
        for i, patient in enumerate(patients_data, 1):
            patient_id = f"P{i:03d}"
            first_name, last_name = migrator.parse_patient_name(
                patient['username'], 
                patient['old_patient_id']
            )
            gender = migrator.normalize_gender(patient['gender'])
            
            print(f"{i:3d}. {patient['username']} -> {patient_id}")
            print(f"     Name: {first_name} {last_name}")
            print(f"     Email: {patient['email'] or 'N/A'}")
            print(f"     Phone: {patient['phone'] or 'N/A'}")
            print(f"     Gender: {gender.value}")
            print(f"     DOB: {patient['date_of_birth'] or 'N/A'}")
            print()
        
        # Check relationships that would be updated
        print("Relationships that would be updated:")
        
        for patient in patients_data:
            old_id = patient['old_patient_id']
            
            # Count appointments
            appointments = db.session.execute(text("""
                SELECT COUNT(*) FROM appointments WHERE patient_id = :patient_id
            """), {'patient_id': old_id}).scalar()
            
            # Count medical records
            medical_records = db.session.execute(text("""
                SELECT COUNT(*) FROM medical_records WHERE patient_id = :patient_id
            """), {'patient_id': old_id}).scalar()
            
            # Count billing records
            billing_records = db.session.execute(text("""
                SELECT COUNT(*) FROM patient_billing WHERE patient_id = :patient_id
            """), {'patient_id': old_id}).scalar()
            
            # Count medical documents
            medical_docs = db.session.execute(text("""
                SELECT COUNT(*) FROM medical_documents WHERE patient_id = :patient_id
            """), {'patient_id': old_id}).scalar()
            
            if any([appointments, medical_records, billing_records, medical_docs]):
                print(f"Patient {patient['username']} (ID: {old_id}):")
                if appointments:
                    print(f"  - {appointments} appointments")
                if medical_records:
                    print(f"  - {medical_records} medical records")
                if billing_records:
                    print(f"  - {billing_records} billing records")
                if medical_docs:
                    print(f"  - {medical_docs} medical documents")
                print()
        
        print("DRY RUN COMPLETED - No changes were made")
        
    except Exception as e:
        print(f"Dry run failed: {str(e)}")


def validate_migration():
    """Run validation checks on the migration."""
    print("VALIDATION MODE - Checking migration status")
    print("="*50)
    
    migrator = PatientDataMigrator()
    validation_results = migrator.validate_migration()
    
    print("Validation Results:")
    all_passed = True
    
    for key, value in validation_results.items():
        if key == 'validation_error':
            print(f"✗ VALIDATION ERROR OCCURRED")
            all_passed = False
        else:
            status = "✓ PASS" if value else "✗ FAIL"
            print(f"{status} {key.replace('_', ' ').title()}")
            if not value:
                all_passed = False
    
    print()
    if all_passed:
        print("✓ ALL VALIDATION CHECKS PASSED")
    else:
        print("✗ SOME VALIDATION CHECKS FAILED")
    
    return all_passed


def run_migration(create_backup_flag=False):
    """Run the actual migration."""
    print("MIGRATION MODE - Making actual changes")
    print("="*50)
    
    if create_backup_flag:
        print("Creating database backup...")
        if not create_backup():
            response = input("Backup failed. Continue anyway? (y/N): ")
            if response.lower() != 'y':
                print("Migration cancelled")
                return False
    
    migrator = PatientDataMigrator()
    
    try:
        print("Starting patient data migration...")
        results = migrator.perform_full_migration()
        
        print("\n" + "="*50)
        print("MIGRATION COMPLETED SUCCESSFULLY")
        print("="*50)
        
        for key, value in results.items():
            print(f"{key.replace('_', ' ').title()}: {value}")
        
        print("\nRunning validation checks...")
        validation_results = migrator.validate_migration()
        
        print("\nValidation Results:")
        all_passed = True
        for key, value in validation_results.items():
            if key == 'validation_error':
                print(f"✗ VALIDATION ERROR OCCURRED")
                all_passed = False
            else:
                status = "✓ PASS" if value else "✗ FAIL"
                print(f"{status} {key.replace('_', ' ').title()}")
                if not value:
                    all_passed = False
        
        if all_passed:
            print("\n✓ MIGRATION COMPLETED AND VALIDATED SUCCESSFULLY")
        else:
            print("\n⚠ MIGRATION COMPLETED BUT VALIDATION ISSUES FOUND")
        
        print("\nMigration Log:")
        for log_entry in migrator.get_migration_log():
            print(f"  {log_entry}")
        
        return True
        
    except PatientMigrationError as e:
        print(f"\n✗ MIGRATION FAILED: {str(e)}")
        print("\nMigration Log:")
        for log_entry in migrator.get_migration_log():
            print(f"  {log_entry}")
        return False


def main():
    """Main function to handle command line arguments and run migration."""
    parser = argparse.ArgumentParser(
        description="Migrate patient data from user-patient relationships to standalone patients"
    )
    parser.add_argument(
        '--dry-run', 
        action='store_true', 
        help='Show what would be migrated without making changes'
    )
    parser.add_argument(
        '--backup', 
        action='store_true', 
        help='Create a database backup before migration'
    )
    parser.add_argument(
        '--validate', 
        action='store_true', 
        help='Only run validation checks'
    )
    
    args = parser.parse_args()
    
    # Create Flask app context
    app = create_app()
    
    with app.app_context():
        try:
            if args.validate:
                success = validate_migration()
                sys.exit(0 if success else 1)
            elif args.dry_run:
                dry_run_migration()
                sys.exit(0)
            else:
                # Confirm before running actual migration
                print("This will migrate patient data from user-patient relationships to standalone patients.")
                print("This is a significant database change that affects:")
                print("- Patient records")
                print("- Appointments")
                print("- Medical records")
                print("- Billing records")
                print("- Medical documents")
                print()
                
                if not args.backup:
                    print("WARNING: No backup will be created!")
                
                response = input("Are you sure you want to proceed? (y/N): ")
                if response.lower() != 'y':
                    print("Migration cancelled")
                    sys.exit(0)
                
                success = run_migration(args.backup)
                sys.exit(0 if success else 1)
                
        except KeyboardInterrupt:
            print("\nMigration cancelled by user")
            sys.exit(1)
        except Exception as e:
            print(f"\nUnexpected error: {str(e)}")
            sys.exit(1)


if __name__ == "__main__":
    main()