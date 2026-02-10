"""Create standalone patient model

Revision ID: 006_create_standalone_patient_model
Revises: 005_add_nurse_role
Create Date: 2026-02-09 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '006_create_standalone_patient_model'
down_revision = '005_add_nurse_role'
branch_labels = None
depends_on = None


def upgrade():
    """Create the new standalone patients table."""
    # Create the new patients_new table
    op.create_table('patients_new',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('patient_id', sa.String(length=20), nullable=False),
        sa.Column('first_name', sa.String(length=50), nullable=False),
        sa.Column('last_name', sa.String(length=50), nullable=False),
        sa.Column('email', sa.String(length=120), nullable=True),
        sa.Column('phone', sa.String(length=20), nullable=False),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('date_of_birth', sa.Date(), nullable=False),
        sa.Column('gender', sa.Enum('MALE', 'FEMALE', 'OTHER', name='gender'), nullable=False),
        sa.Column('emergency_contact', sa.String(length=100), nullable=True),
        sa.Column('emergency_phone', sa.String(length=20), nullable=True),
        sa.Column('medical_history', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create indexes
    op.create_index(op.f('ix_patients_new_patient_id'), 'patients_new', ['patient_id'], unique=True)


def downgrade():
    """Drop the standalone patients table."""
    op.drop_index(op.f('ix_patients_new_patient_id'), table_name='patients_new')
    op.drop_table('patients_new')