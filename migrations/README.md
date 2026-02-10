# Database Migrations

This directory contains database migration files for the Hospital Management System. The migration system is built using Flask-Migrate (Alembic) and provides version control for database schema changes.

## Migration Files

- `alembic.ini` - Alembic configuration file
- `env.py` - Migration environment configuration
- `script.py.mako` - Template for generating migration files
- `versions/` - Directory containing migration files

## Available Commands

### Initialize Database
```bash
flask init-db
```
Initializes the database schema and creates the default admin user.

### Run Migrations
```bash
flask migrate-db
```
Applies all pending migrations to the database.

### Create New Migration
```bash
flask create-migration -m "Description of changes"
```
Generates a new migration file based on model changes.

### Create Empty Revision
```bash
flask create-revision -m "Custom migration"
```
Creates an empty migration file for manual database changes.

### Database Information
```bash
flask db-info
```
Shows current database status and table counts.

## Migration Workflow

1. **Make Model Changes**: Modify your SQLAlchemy models in the `app/models/` directory
2. **Generate Migration**: Run `flask create-migration -m "Description"`
3. **Review Migration**: Check the generated file in `migrations/versions/`
4. **Apply Migration**: Run `flask migrate-db` to apply changes
5. **Verify Changes**: Use `flask db-info` to confirm the migration was successful

## Initial Migration

The initial migration (`001_initial_migration.py`) creates all the base tables:

- `users` - Base user accounts with roles
- `doctors` - Doctor profile extensions
- `patients` - Patient profile extensions
- `appointments` - Appointment scheduling
- `transactions` - Financial transactions
- `salaries` - Staff salary management
- `patient_billing` - Patient billing and payments
- `medical_records` - Patient medical records
- `medical_documents` - Medical document attachments

## Best Practices

1. **Always Review**: Review generated migration files before applying them
2. **Backup First**: Backup your database before running migrations in production
3. **Test Migrations**: Test migrations in development environment first
4. **Descriptive Messages**: Use clear, descriptive messages for migrations
5. **Small Changes**: Keep migrations focused on specific changes

## Rollback

To rollback migrations, you can:

1. Use Alembic commands directly (requires Flask-Migrate setup)
2. Restore from database backup
3. Use the `flask reset-db` command (WARNING: Deletes all data)

## Production Deployment

For production deployments:

1. Run migrations as part of your deployment process
2. Always backup the database before migrations
3. Test migrations in staging environment first
4. Monitor the migration process for errors

## Troubleshooting

### Migration Fails
- Check database connectivity
- Verify migration file syntax
- Check for conflicting schema changes
- Review error logs

### Schema Conflicts
- Resolve model conflicts before generating migrations
- Use manual revisions for complex schema changes
- Consider data migration scripts for complex transformations

### Performance Issues
- Large table migrations may take time
- Consider maintenance windows for production
- Use batch operations for large data changes

## Example Migration Commands

```bash
# Initialize new database
flask init-db

# Add sample data
flask seed-db

# Create migration for new field
flask create-migration -m "Add phone field to users"

# Apply all pending migrations
flask migrate-db

# Check database status
flask db-info

# Reset database (development only)
flask reset-db
```