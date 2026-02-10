"""Add NURSE role to UserRole enum

Revision ID: 005
Revises: 004
Create Date: 2026-02-09 16:15:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '005_add_nurse_role'
down_revision = '004_ensure_auto_increment_ids'
branch_labels = None
depends_on = None


def upgrade():
    """Add NURSE role to UserRole enum."""
    # For MySQL, we need to alter the enum to add the new value
    op.execute("ALTER TABLE users MODIFY COLUMN role ENUM('ADMIN', 'DOCTOR', 'NURSE', 'PATIENT', 'RECEPTION_MANAGER') NOT NULL")


def downgrade():
    """Remove NURSE role from UserRole enum."""
    # First, update any existing NURSE users to a different role (e.g., RECEPTION_MANAGER)
    op.execute("UPDATE users SET role = 'RECEPTION_MANAGER' WHERE role = 'NURSE'")
    
    # Then remove NURSE from the enum
    op.execute("ALTER TABLE users MODIFY COLUMN role ENUM('ADMIN', 'DOCTOR', 'PATIENT', 'RECEPTION_MANAGER') NOT NULL")