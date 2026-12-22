"""hybrid_retrieval

Revision ID: 005_hybrid_retrieval
Revises: 004_chat_system
Create Date: 2026-09-15 21:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '005_hybrid_retrieval'
down_revision: Union[str, None] = '004_chat_system'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'query_logs',
        sa.Column('retrieval_strategy', sa.String(length=50), server_default='dense', nullable=False)
    )
    op.create_index(op.f('ix_query_logs_retrieval_strategy'), 'query_logs', ['retrieval_strategy'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_query_logs_retrieval_strategy'), table_name='query_logs')
    op.drop_column('query_logs', 'retrieval_strategy')
