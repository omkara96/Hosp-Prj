"""Add appointment billing items table

Revision ID: 003
Revises: 002
Create Date: 2026-01-11 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade():
    """Add appointment billing items table for additional charges."""
    
    # Create appointment_billing_items table
    op.create_table('appointment_billing_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('appointment_id', sa.Integer(), nullable=False),
        sa.Column('description', sa.String(length=200), nullable=False),
        sa.Column('amount', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['appointment_id'], ['appointments.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create index on appointment_id for faster queries
    op.create_index('ix_appointment_billing_items_appointment_id', 'appointment_billing_items', ['appointment_id'])


def downgrade():
    """Remove appointment billing items table."""
    
    # Drop index and table
    op.drop_index('ix_appointment_billing_items_appointment_id', table_name='appointment_billing_items')
    op.drop_table('appointment_billing_items')