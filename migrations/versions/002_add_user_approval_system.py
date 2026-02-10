"""Add user approval system

Revision ID: 002
Revises: 001
Create Date: 2026-01-10 18:30:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade():
    """Add approval system fields and tables."""
    
    # Add approval status enum values
    approval_status_enum = sa.Enum('PENDING', 'APPROVED', 'REJECTED', name='approvalstatus')
    approval_action_enum = sa.Enum('CREATED', 'APPROVED', 'REJECTED', 'DISABLED', 'ENABLED', name='approvalaction')
    notification_type_enum = sa.Enum('USER_REGISTRATION', 'APPROVAL_REQUIRED', 'USER_APPROVED', 'USER_REJECTED', name='notificationtype')
    
    # Add new columns to users table
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('approval_status', approval_status_enum, nullable=False, server_default='PENDING'))
        batch_op.add_column(sa.Column('created_by', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('approved_by', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('approved_at', sa.DateTime(), nullable=True))
        
        # Add foreign key constraints
        batch_op.create_foreign_key('fk_users_created_by', 'users', ['created_by'], ['id'])
        batch_op.create_foreign_key('fk_users_approved_by', 'users', ['approved_by'], ['id'])
        
        # Add index for approval_status
        batch_op.create_index('ix_users_approval_status', ['approval_status'])
    
    # Create user_approval_logs table
    op.create_table('user_approval_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('action', approval_action_enum, nullable=False),
        sa.Column('performed_by', sa.Integer(), nullable=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('previous_status', sa.String(length=50), nullable=True),
        sa.Column('new_status', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['performed_by'], ['users.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Create pending_notifications table
    op.create_table('pending_notifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('notification_type', notification_type_enum, nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('message', sa.Text(), nullable=True),
        sa.Column('is_read', sa.Boolean(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('read_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    
    # Update existing users to APPROVED status (they were created before approval system)
    op.execute("UPDATE users SET approval_status = 'APPROVED' WHERE approval_status = 'PENDING'")


def downgrade():
    """Remove approval system fields and tables."""
    
    # Drop tables
    op.drop_table('pending_notifications')
    op.drop_table('user_approval_logs')
    
    # Remove columns from users table
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_index('ix_users_approval_status')
        batch_op.drop_constraint('fk_users_approved_by', type_='foreignkey')
        batch_op.drop_constraint('fk_users_created_by', type_='foreignkey')
        batch_op.drop_column('approved_at')
        batch_op.drop_column('approved_by')
        batch_op.drop_column('created_by')
        batch_op.drop_column('approval_status')
    
    # Drop enum types
    op.execute("DROP TYPE IF EXISTS approvalstatus")
    op.execute("DROP TYPE IF EXISTS approvalaction")
    op.execute("DROP TYPE IF EXISTS notificationtype")