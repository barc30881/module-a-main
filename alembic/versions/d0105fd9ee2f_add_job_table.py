"""Add Job table

Revision ID: d0105fd9ee2f
Revises: 
Create Date: 2025-11-04 17:52:20.792985

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd0105fd9ee2f'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Create jobs table
    op.create_table(
        'jobs',
        sa.Column('job_id', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('input_data', sa.String(), nullable=False),
        sa.Column('result_data', sa.String(), nullable=True),
        sa.Column('error_message', sa.String(), nullable=True),
        sa.Column('feature_set_hash', sa.String(), nullable=True),
        sa.Column('data_window_start', sa.DateTime(timezone=True), nullable=True),
        sa.Column('data_window_end', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('user_id', sa.String(), nullable=True),
        sa.PrimaryKeyConstraint('job_id')
    )
    
    # Create indexes
    op.create_index('ix_jobs_status', 'jobs', ['status'])
    op.create_index('ix_jobs_feature_set_hash', 'jobs', ['feature_set_hash'])
    op.create_index('ix_jobs_user_id', 'jobs', ['user_id'])
    op.create_index('ix_user_status', 'jobs', ['user_id', 'status'])
    op.create_index('ix_created_at', 'jobs', ['created_at'])


def downgrade() -> None:
    """Downgrade schema."""
    # Drop indexes
    op.drop_index('ix_created_at', table_name='jobs')
    op.drop_index('ix_user_status', table_name='jobs')
    op.drop_index('ix_jobs_user_id', table_name='jobs')
    op.drop_index('ix_jobs_feature_set_hash', table_name='jobs')
    op.drop_index('ix_jobs_status', table_name='jobs')
    
    # Drop table
    op.drop_table('jobs')
