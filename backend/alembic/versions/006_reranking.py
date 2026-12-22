"""reranking

Revision ID: 006_reranking
Revises: 005_hybrid_retrieval
Create Date: 2026-09-15 21:35:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '006_reranking'
down_revision: Union[str, None] = '005_hybrid_retrieval'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'query_logs',
        sa.Column('reranking_enabled', sa.Boolean(), server_default='false', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('reranker_provider', sa.String(length=50), nullable=True)
    )
    op.add_column(
        'query_logs',
        sa.Column('reranker_model', sa.String(length=100), nullable=True)
    )
    op.add_column(
        'query_logs',
        sa.Column('reranking_latency_ms', sa.Float(), server_default='0.0', nullable=False)
    )


def downgrade() -> None:
    op.drop_column('query_logs', 'reranking_latency_ms')
    op.drop_column('query_logs', 'reranker_model')
    op.drop_column('query_logs', 'reranker_provider')
    op.drop_column('query_logs', 'reranking_enabled')
