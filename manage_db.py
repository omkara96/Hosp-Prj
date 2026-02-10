#!/usr/bin/env python3
"""
Database Management Script

This script provides a convenient interface for managing database
operations including initialization, migrations, and seeding.
"""

import os
import sys
import click
from flask.cli import FlaskGroup

def create_app():
    """Create Flask app for CLI operations."""
    from app import create_app
    return create_app()

@click.group(cls=FlaskGroup, create_app=create_app)
def cli():
    """Hospital Management System Database Management."""
    pass

@cli.command()
def setup():
    """Complete database setup for new installation."""
    click.echo("🏥 Hospital Management System - Database Setup")
    click.echo("=" * 50)
    
    # Initialize database
    click.echo("1. Initializing database schema...")
    os.system("flask init-db")
    
    # Ask about sample data
    if click.confirm("\n2. Would you like to add sample data for development?"):
        click.echo("Adding sample data...")
        os.system("flask seed-db")
    
    click.echo("\n✅ Database setup complete!")
    click.echo("\nNext steps:")
    click.echo("1. Start the application: python run.py")
    click.echo("2. Login with admin credentials:")
    click.echo("   - Username: admin")
    click.echo("   - Password: admin123")
    click.echo("   - Email: admin@hospital.com")
    click.echo("\n⚠️  Remember to change the default admin password!")

@cli.command()
def status():
    """Show database status and information."""
    click.echo("📊 Database Status")
    click.echo("=" * 30)
    os.system("flask db-info")

@cli.command()
def backup():
    """Create a backup of the database."""
    click.echo("💾 Creating database backup...")
    
    # For MariaDB/MySQL databases
    import subprocess
    from datetime import datetime
    
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = f"backup_{timestamp}_hospital_dev.sql"
        
        # Use mysqldump to create backup
        cmd = [
            "mysqldump",
            "-h", "localhost",
            "-P", "3306",
            "-u", "root",
            "-proot",
            "hospital_dev"
        ]
        
        with open(backup_file, 'w') as f:
            result = subprocess.run(cmd, stdout=f, stderr=subprocess.PIPE, text=True)
        
        if result.returncode == 0:
            click.echo(f"✅ Backup created: {backup_file}")
        else:
            click.echo(f"❌ Backup failed: {result.stderr}")
            
    except FileNotFoundError:
        click.echo("❌ mysqldump not found. Please install MySQL client tools.")
    except Exception as e:
        click.echo(f"❌ Backup failed: {str(e)}")
        
        # Fallback: Show manual backup instructions
        click.echo("\n📝 Manual backup instructions:")
        click.echo("mysqldump -h localhost -P 3306 -u root -proot hospital_dev > backup.sql")

@cli.command()
@click.option('--force', is_flag=True, help='Force reset without confirmation')
def reset(force):
    """Reset database (WARNING: Deletes all data!)."""
    if not force:
        click.echo("⚠️  WARNING: This will delete ALL data!")
        if not click.confirm("Are you sure?"):
            return
    
    click.echo("🔄 Resetting database...")
    os.system("flask reset-db")

@cli.command()
def migrate():
    """Run database migrations."""
    click.echo("🔄 Running migrations...")
    os.system("flask migrate-db")

@cli.command()
@click.argument('message')
def new_migration(message):
    """Create a new migration file."""
    click.echo(f"📝 Creating migration: {message}")
    os.system(f'flask create-migration -m "{message}"')

if __name__ == '__main__':
    cli()