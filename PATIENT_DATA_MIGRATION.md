# Patient Data Migration Guide

This document describes the patient data migration process that converts the hospital management system from a user-patient relationship model to a standalone patient data model.

## Overview

The migration transforms the system to:
- Remove patient login capabilities completely
- Treat patients as data entities managed by hospital staff
- Preserve all existing appointment, billing, and medical record relationships
- Maintain data integrity throughout the process

## Migration Components

### 1. Database Migration Script
- **File**: `migrations/versions/007_migrate_patient_data.py`
- **Purpose**: Alembic migration script that performs the database schema changes
- **Features**: 
  - Uses the PatientDataMigrator utility class
  - Includes fallback SQL implementation
  - Provides rollback capabilities

### 2. Migration Utility Class
- **File**: `app/utils/patient_migration.py`
- **Purpose**: Comprehensive utility class for patient data migration
- **Features**:
  - Structured migration process with logging
  - Data validation and integrity checks
  - Error handling and rollback capabilities
  - Migration validation

### 3. Command Line Migration Tool
- **File**: `migrate_patient_data.py`
- **Purpose**: Standalone script for running migrations with options
- **Features**:
  - Dry-run mode to preview changes
  - Database backup creation
  - Validation-only mode
  - Interactive confirmation

### 4. Migration Test Suite
- **File**: `test_patient_migration.py`
- **Purpose**: Comprehensive testing of migration functionality
- **Features**:
  - Creates test data
  - Runs migration in test environment
  - Validates results
  - Cleans up test data

## Migration Process

### Step 1: Extract Patient Data
- Queries existing user-patient relationships
- Extracts patient information from users with PATIENT role
- Preserves all patient attributes and metadata

### Step 2: Create Standalone Patients
- Generates unique patient IDs (P001, P002, etc.)
- Parses names from usernames
- Normalizes gender values
- Creates records in `patients_new` table

### Step 3: Update Relationships
- Updates appointments to reference new patient IDs
- Updates medical records to reference new patient IDs
- Updates billing records to reference new patient IDs
- Updates medical documents to reference new patient IDs

### Step 4: Disable Patient Users
- Sets patient user accounts to inactive
- Changes approval status to REJECTED
- Preserves user records for audit purposes

## Usage Instructions

### Testing the Migration

Before running on production data, test the migration:

```bash
# Run the migration test suite
python test_patient_migration.py
```

### Preview Migration Changes

To see what would be migrated without making changes:

```bash
# Dry run mode
python migrate_patient_data.py --dry-run
```

### Run Migration with Backup

To run the actual migration with database backup:

```bash
# Create backup and run migration
python migrate_patient_data.py --backup
```

### Validate Migration

To check if a migration was successful:

```bash
# Validation only
python migrate_patient_data.py --validate
```

### Using Alembic

To run the migration through Alembic:

```bash
# Run the migration
flask db upgrade

# Or specifically run this migration
alembic upgrade 007_migrate_patient_data
```

## Data Mapping

### Patient ID Generation
- Old patient IDs (linked to user IDs) → New sequential IDs
- Patient identifiers: P001, P002, P003, etc.
- Maintains creation order from original data

### Name Parsing
- Username "john_doe" → First: "john", Last: "doe"
- Username "johnsmith" → First: "johnsmith", Last: "Unknown"
- Empty username → First: "Patient{ID}", Last: "Unknown"

### Gender Normalization
- "male", "MALE", "Male" → "MALE"
- "female", "FEMALE", "Female" → "FEMALE"
- Any other value → "OTHER"

## Validation Checks

The migration includes comprehensive validation:

1. **Standalone Patients Created**: Verifies new patient records exist
2. **Patient Users Disabled**: Confirms old patient users are inactive
3. **Appointments Properly Linked**: Ensures no orphaned appointments
4. **Medical Records Properly Linked**: Ensures no orphaned medical records
5. **Billing Records Properly Linked**: Ensures no orphaned billing records

## Rollback Process

### Automatic Rollback
```bash
# Rollback the migration
alembic downgrade 006_create_standalone_patient_model
```

### Manual Rollback Steps
1. Re-enable patient user accounts
2. Clear standalone patients table
3. Restore original foreign key relationships (manual intervention required)

## Safety Features

### Data Preservation
- Original patient user accounts are disabled, not deleted
- All relationship data is preserved during migration
- Migration creates comprehensive logs for audit

### Error Handling
- Database transactions ensure atomicity
- Rollback capabilities for failed migrations
- Comprehensive error logging and reporting

### Backup Recommendations
- Always create database backup before migration
- Test migration on copy of production data first
- Validate migration results before proceeding

## Troubleshooting

### Common Issues

1. **Migration Fails with Import Error**
   - The migration script includes fallback SQL implementation
   - Check Python path and app module availability

2. **Validation Failures**
   - Check for orphaned records in relationships
   - Verify foreign key constraints are properly updated
   - Review migration logs for specific errors

3. **Performance Issues**
   - Large datasets may require batch processing
   - Consider running during low-usage periods
   - Monitor database performance during migration

### Recovery Procedures

1. **Partial Migration Failure**
   - Use rollback functionality
   - Check migration logs for specific failure point
   - Fix issues and re-run migration

2. **Data Integrity Issues**
   - Run validation checks to identify problems
   - Use backup to restore if necessary
   - Manual data correction may be required

## Post-Migration Steps

After successful migration:

1. **Update Application Code**
   - Modify patient-related routes and controllers
   - Update templates to remove patient login references
   - Test all patient management workflows

2. **Update Database Models**
   - Switch to using StandalonePatient model
   - Update relationship definitions
   - Remove old Patient model references

3. **System Testing**
   - Test patient creation and management
   - Verify appointment booking works
   - Test billing and medical record functionality
   - Validate printing capabilities

## Monitoring and Maintenance

### Post-Migration Monitoring
- Monitor application logs for patient-related errors
- Check database performance after migration
- Validate data integrity periodically

### Cleanup Tasks
- After confirming migration success, consider removing old patient user records
- Archive migration logs for audit purposes
- Update documentation and training materials

## Support and Documentation

For issues or questions:
1. Check migration logs for detailed error information
2. Run validation checks to identify specific problems
3. Review this documentation for troubleshooting steps
4. Contact system administrator for complex issues

## Migration Checklist

- [ ] Test migration on development/staging environment
- [ ] Create database backup
- [ ] Run dry-run to preview changes
- [ ] Execute migration during low-usage period
- [ ] Validate migration results
- [ ] Test patient management workflows
- [ ] Update application code as needed
- [ ] Monitor system for issues
- [ ] Document any custom changes or issues encountered