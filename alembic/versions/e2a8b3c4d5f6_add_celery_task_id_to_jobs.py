"""Add celery_task_id to jobs

Revision ID: e2a8b3c4d5f6
Revises: d0105fd9ee2f
Create Date: 2025-11-06 10:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e2a8b3c4d5f6'
down_revision: Union[str, Sequence[str], None] = 'd0105fd9ee2f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add celery_task_id column to jobs table."""
    # Add celery_task_id column
    op.add_column(
        'jobs',
        sa.Column('celery_task_id', sa.String(), nullable=True)
    )
    
    # Create index for celery_task_id
    op.create_index(
        'ix_jobs_celery_task_id',
        'jobs',
        ['celery_task_id']
    )


def downgrade() -> None:
    """Remove celery_task_id column from jobs table."""
    # Drop index
    op.drop_index('ix_jobs_celery_task_id', table_name='jobs')
    
    # Drop column
    op.drop_column('jobs', 'celery_task_id')
