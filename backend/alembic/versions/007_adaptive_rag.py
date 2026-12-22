"""adaptive rag

Revision ID: 007_adaptive_rag
Revises: 006_reranking
Create Date: 2026-09-16 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '007_adaptive_rag'
down_revision: Union[str, None] = '006_reranking'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'query_logs',
        sa.Column('adaptive_enabled', sa.Boolean(), server_default='false', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('adaptive_query_type', sa.String(length=50), nullable=True)
    )
    op.add_column(
        'query_logs',
        sa.Column('adaptive_confidence', sa.Float(), nullable=True)
    )
    op.add_column(
        'query_logs',
        sa.Column('adaptive_strategy', sa.String(length=50), nullable=True)
    )
    op.add_column(
        'query_logs',
        sa.Column('adaptive_reason', sa.Text(), nullable=True)
    )
    op.add_column(
        'query_logs',
        sa.Column('query_analysis_latency_ms', sa.Float(), server_default='0.0', nullable=False)
    )


def downgrade() -> None:
    op.drop_column('query_logs', 'query_analysis_latency_ms')
    op.drop_column('query_logs', 'adaptive_reason')
    op.drop_column('query_logs', 'adaptive_strategy')
    op.drop_column('query_logs', 'adaptive_confidence')
    op.drop_column('query_logs', 'adaptive_query_type')
    op.drop_column('query_logs', 'adaptive_enabled')
