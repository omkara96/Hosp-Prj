"""
Flask CLI Commands

This module contains custom CLI commands for the Hospital Management System.
"""

import click
from flask.cli import with_appcontext
from app.utils.data_migration import (
    fix_cancelled_appointment_billing,
    verify_cancelled_appointment_billing,
    get_billing_summary_for_cancelled_appointments
)
from app.utils.database_init import (
    init_database,
    create_admin_user,
    seed_sample_data,
    reset_database,
    get_database_info,
    check_database_health
)
from flask_migrate import upgrade, migrate, init, revision


@click.command()
@with_appcontext
def init_db():
    """Initialize the database schema."""
    click.echo("Initializing database schema...")
    
    if init_database():
        click.echo("✅ Database schema initialized successfully!")
    else:
        click.echo("❌ Failed to initialize database schema!")
        return
    
    # Check if admin user exists, create if not
    click.echo("Checking for admin user...")
    success, user, message = create_admin_user()
    
    if success:
        if "already exists" in message:
            click.echo(f"ℹ️  {message}")
        else:
            click.echo(f"✅ {message}")
            click.echo("Default admin credentials:")
            click.echo("  Username: admin")
            click.echo("  Password: admin123")
            click.echo("  Email: admin@hospital.com")
            click.echo("⚠️  Please change the default password after first login!")
    else:
        click.echo(f"❌ {message}")


@click.command()
@click.option('--username', default='admin', help='Admin username')
@click.option('--email', default='admin@hospital.com', help='Admin email')
@click.option('--password', prompt=True, hide_input=True, help='Admin password')
@with_appcontext
def create_admin(username, email, password):
    """Create an admin user."""
    click.echo(f"Creating admin user: {username}")
    
    success, user, message = create_admin_user(username, email, password)
    
    if success:
        click.echo(f"✅ {message}")
        if user:
            click.echo(f"Admin user created with ID: {user.id}")
    else:
        click.echo(f"❌ {message}")


@click.command()
@with_appcontext
def seed_db():
    """Seed the database with sample data."""
    click.echo("Seeding database with sample data...")
    
    # Check database health first
    health = check_database_health()
    if not health['database_connected']:
        click.echo("❌ Database connection failed!")
        return
    
    if not health['admin_user_exists']:
        click.echo("⚠️  No admin user found. Creating default admin user first...")
        success, user, message = create_admin_user()
        if not success:
            click.echo(f"❌ Failed to create admin user: {message}")
            return
        click.echo("✅ Admin user created")
    
    # Confirm before seeding
    if not click.confirm("This will add sample data to your database. Continue?"):
        click.echo("Operation cancelled.")
        return
    
    if seed_sample_data():
        click.echo("✅ Sample data seeded successfully!")
        
        # Show summary
        info = get_database_info()
        click.echo("\nDatabase summary:")
        click.echo(f"  Users: {info.get('users', 0)}")
        click.echo(f"  Doctors: {info.get('doctors', 0)}")
        click.echo(f"  Patients: {info.get('patients', 0)}")
        click.echo(f"  Appointments: {info.get('appointments', 0)}")
        click.echo(f"  Transactions: {info.get('transactions', 0)}")
        click.echo(f"  Medical Records: {info.get('medical_records', 0)}")
    else:
        click.echo("❌ Failed to seed sample data!")


@click.command()
@with_appcontext
def reset_db():
    """Reset the database (WARNING: Deletes all data!)."""
    click.echo("⚠️  WARNING: This will delete ALL data in the database!")
    click.echo("This action cannot be undone.")
    
    if not click.confirm("Are you sure you want to reset the database?"):
        click.echo("Operation cancelled.")
        return
    
    if not click.confirm("This will permanently delete all data. Are you absolutely sure?"):
        click.echo("Operation cancelled.")
        return
    
    click.echo("Resetting database...")
    
    if reset_database():
        click.echo("✅ Database reset successfully!")
        
        # Offer to create admin user
        if click.confirm("Would you like to create an admin user now?"):
            success, user, message = create_admin_user()
            if success:
                click.echo(f"✅ {message}")
                click.echo("Default admin credentials:")
                click.echo("  Username: admin")
                click.echo("  Password: admin123")
                click.echo("  Email: admin@hospital.com")
            else:
                click.echo(f"❌ {message}")
    else:
        click.echo("❌ Failed to reset database!")


@click.command()
@with_appcontext
def db_info():
    """Show database information."""
    click.echo("Database Information")
    click.echo("=" * 50)
    
    health = check_database_health()
    
    if health['database_connected']:
        click.echo("✅ Database: Connected")
    else:
        click.echo("❌ Database: Not connected")
        if 'error' in health:
            click.echo(f"   Error: {health['error']}")
        return
    
    if health['admin_user_exists']:
        click.echo("✅ Admin User: Exists")
    else:
        click.echo("❌ Admin User: Not found")
    
    click.echo(f"📊 Status: {health['status']}")
    
    info = health['tables_info']
    if info:
        click.echo("\nTable Counts:")
        click.echo(f"  Users: {info.get('users', 0)}")
        click.echo(f"  - Admins: {info.get('admin_users', 0)}")
        click.echo(f"  - Doctors: {info.get('doctors', 0)}")
        click.echo(f"  - Patients: {info.get('patients', 0)}")
        click.echo(f"  Appointments: {info.get('appointments', 0)}")
        click.echo(f"  Financial Records:")
        click.echo(f"  - Transactions: {info.get('transactions', 0)}")
        click.echo(f"  - Salaries: {info.get('salaries', 0)}")
        click.echo(f"  - Patient Billing: {info.get('patient_billing', 0)}")
        click.echo(f"  Medical Records: {info.get('medical_records', 0)}")
        click.echo(f"  Medical Documents: {info.get('medical_documents', 0)}")


@click.command()
@with_appcontext
def migrate_db():
    """Run database migrations."""
    click.echo("Running database migrations...")
    
    try:
        # Run migrations
        upgrade()
        click.echo("✅ Database migrations completed successfully!")
        
        # Show database info after migration
        info = get_database_info()
        click.echo("\nDatabase summary after migration:")
        click.echo(f"  Users: {info.get('users', 0)}")
        click.echo(f"  Doctors: {info.get('doctors', 0)}")
        click.echo(f"  Patients: {info.get('patients', 0)}")
        click.echo(f"  Appointments: {info.get('appointments', 0)}")
        
    except Exception as e:
        click.echo(f"❌ Migration failed: {str(e)}")


@click.command()
@click.option('--message', '-m', required=True, help='Migration message')
@with_appcontext
def create_migration(message):
    """Create a new migration file."""
    click.echo(f"Creating migration: {message}")
    
    try:
        # Create migration
        migrate(message=message)
        click.echo("✅ Migration file created successfully!")
        click.echo("Review the generated migration file before running 'flask migrate-db'")
        
    except Exception as e:
        click.echo(f"❌ Failed to create migration: {str(e)}")


@click.command()
@click.option('--message', '-m', default='Empty revision', help='Revision message')
@with_appcontext
def create_revision(message):
    """Create an empty revision file for manual migration."""
    click.echo(f"Creating empty revision: {message}")
    
    try:
        # Create empty revision
        revision(message=message)
        click.echo("✅ Empty revision file created successfully!")
        click.echo("Edit the generated file to add your custom migration logic")
        
    except Exception as e:
        click.echo(f"❌ Failed to create revision: {str(e)}")


@click.command()
@with_appcontext
def check_billing():
    """Check the status of billing records for cancelled appointments."""
    
    click.echo("=" * 60)
    click.echo("BILLING STATUS CHECK")
    click.echo("=" * 60)
    
    verification = verify_cancelled_appointment_billing()
    summary = get_billing_summary_for_cancelled_appointments()
    
    click.echo(f"Total cancelled appointments: {verification['total_cancelled_appointments']}")
    click.echo(f"Total billing records: {summary['total_records']}")
    click.echo()
    
    click.echo("Billing records by status:")
    for status, count in summary['by_status'].items():
        click.echo(f"  {status}: {count}")
    click.echo()
    
    click.echo(f"Total amount: ${summary['total_amount']:.2f}")
    click.echo(f"Total paid: ${summary['total_paid']:.2f}")
    click.echo(f"Total outstanding: ${summary['total_outstanding']:.2f}")
    click.echo()
    
    if verification['is_consistent']:
        click.echo("✅ All billing records are consistent!")
    else:
        click.echo("❌ Issues found:")
        if verification['billing_status_issues'] > 0:
            click.echo(f"  - {verification['billing_status_issues']} records with wrong status")
        if verification['billing_balance_issues'] > 0:
            click.echo(f"  - {verification['billing_balance_issues']} records with outstanding balance")
        click.echo()
        click.echo("Run 'flask fix-billing' to fix these issues.")


@click.command()
@with_appcontext
def fix_billing():
    """Fix billing records for cancelled appointments."""
    
    click.echo("=" * 60)
    click.echo("FIXING CANCELLED APPOINTMENT BILLING")
    click.echo("=" * 60)
    
    # Get summary before fix
    click.echo("Checking current state...")
    verification = verify_cancelled_appointment_billing()
    summary = get_billing_summary_for_cancelled_appointments()
    
    click.echo(f"Total cancelled appointments: {verification['total_cancelled_appointments']}")
    click.echo(f"Billing records with wrong status: {verification['billing_status_issues']}")
    click.echo(f"Billing records with outstanding balance: {verification['billing_balance_issues']}")
    click.echo(f"Total outstanding amount: ${summary['total_outstanding']:.2f}")
    click.echo()
    
    if verification['is_consistent']:
        click.echo("✅ All billing records are already consistent. No fix needed.")
        return
    
    # Confirm before proceeding
    if not click.confirm("Do you want to fix these billing records?"):
        click.echo("Operation cancelled.")
        return
    
    # Apply the fix
    click.echo("Applying fix...")
    result = fix_cancelled_appointment_billing()
    
    if result['success']:
        click.echo()
        click.echo("=" * 60)
        click.echo("FIX COMPLETED SUCCESSFULLY!")
        click.echo("=" * 60)
        click.echo(f"✅ Processed {result['appointments_processed']} cancelled appointments")
        click.echo(f"✅ Updated {result['billing_records_updated']} billing records")
        click.echo(f"✅ Cleared ${result['outstanding_cleared']:.2f} in outstanding balances")
        
        # Verify the fix
        click.echo()
        click.echo("Verifying fix...")
        verification = verify_cancelled_appointment_billing()
        
        if verification['is_consistent']:
            click.echo("✅ All billing records are now consistent!")
        else:
            click.echo("⚠️  Some issues may still exist. Please check manually.")
            
    else:
        click.echo()
        click.echo("❌ Fix failed!")
        click.echo(f"Error: {result['message']}")


def init_app(app):
    """Initialize CLI commands with the Flask app."""
    app.cli.add_command(init_db)
    app.cli.add_command(create_admin)
    app.cli.add_command(seed_db)
    app.cli.add_command(reset_db)
    app.cli.add_command(migrate_db)
    app.cli.add_command(create_migration)
    app.cli.add_command(create_revision)
    app.cli.add_command(db_info)
    app.cli.add_command(fix_billing)
    app.cli.add_command(check_billing)