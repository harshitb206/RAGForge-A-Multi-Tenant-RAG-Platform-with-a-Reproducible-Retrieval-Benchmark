"""context compression and answer verification

Revision ID: 008_compression_verification
Revises: 007_adaptive_rag
Create Date: 2026-09-16 16:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '008_compression_verification'
down_revision: Union[str, None] = '007_adaptive_rag'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'query_logs',
        sa.Column('compression_enabled', sa.Boolean(), server_default='false', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('original_context_chars', sa.Integer(), server_default='0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('compressed_context_chars', sa.Integer(), server_default='0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('compression_ratio', sa.Float(), server_default='1.0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('compression_latency_ms', sa.Float(), server_default='0.0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('original_chunk_count', sa.Integer(), server_default='0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('retained_chunk_count', sa.Integer(), server_default='0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('verification_enabled', sa.Boolean(), server_default='false', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('verification_verified', sa.Boolean(), nullable=True)
    )
    op.add_column(
        'query_logs',
        sa.Column('verification_confidence', sa.Float(), nullable=True)
    )
    op.add_column(
        'query_logs',
        sa.Column('supported_claim_count', sa.Integer(), server_default='0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('partially_supported_claim_count', sa.Integer(), server_default='0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('unsupported_claim_count', sa.Integer(), server_default='0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('verification_latency_ms', sa.Float(), server_default='0.0', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('verification_retry_attempted', sa.Boolean(), server_default='false', nullable=False)
    )
    op.add_column(
        'query_logs',
        sa.Column('verification_retry_succeeded', sa.Boolean(), server_default='false', nullable=False)
    )


def downgrade() -> None:
    op.drop_column('query_logs', 'verification_retry_succeeded')
    op.drop_column('query_logs', 'verification_retry_attempted')
    op.drop_column('query_logs', 'verification_latency_ms')
    op.drop_column('query_logs', 'unsupported_claim_count')
    op.drop_column('query_logs', 'partially_supported_claim_count')
    op.drop_column('query_logs', 'supported_claim_count')
    op.drop_column('query_logs', 'verification_confidence')
    op.drop_column('query_logs', 'verification_verified')
    op.drop_column('query_logs', 'verification_enabled')
    op.drop_column('query_logs', 'retained_chunk_count')
    op.drop_column('query_logs', 'original_chunk_count')
    op.drop_column('query_logs', 'compression_latency_ms')
    op.drop_column('query_logs', 'compression_ratio')
    op.drop_column('query_logs', 'compressed_context_chars')
    op.drop_column('query_logs', 'original_context_chars')
    op.drop_column('query_logs', 'compression_enabled')
