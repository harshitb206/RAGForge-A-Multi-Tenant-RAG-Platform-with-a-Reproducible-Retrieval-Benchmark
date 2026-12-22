"""advanced rag tables and columns

Revision ID: 010_advanced_rag
Revises: 009_evaluation_lab
Create Date: 2026-09-16 22:15:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '010_advanced_rag'
down_revision: Union[str, None] = '009_evaluation_lab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add columns to document_chunks table
    op.add_column('document_chunks', sa.Column('parent_chunk_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('document_chunks.id', ondelete='SET NULL'), nullable=True))
    op.add_column('document_chunks', sa.Column('is_parent', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('document_chunks', sa.Column('contextual_content', sa.Text(), nullable=True))
    op.create_index('ix_document_chunks_parent_chunk_id', 'document_chunks', ['parent_chunk_id'], unique=False)

    # 2. Add columns to query_logs table
    op.add_column('query_logs', sa.Column('advanced_rag_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('query_logs', sa.Column('query_rewriting_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('query_logs', sa.Column('rewritten_query', sa.String(length=1000), nullable=True))
    op.add_column('query_logs', sa.Column('query_expansion_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('query_logs', sa.Column('expanded_queries', sa.JSON(), nullable=True))
    op.add_column('query_logs', sa.Column('multi_query_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('query_logs', sa.Column('multi_query_count', sa.Integer(), nullable=True, server_default='0'))
    op.add_column('query_logs', sa.Column('hyde_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('query_logs', sa.Column('hyde_document', sa.Text(), nullable=True))
    op.add_column('query_logs', sa.Column('parent_child_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('query_logs', sa.Column('contextual_retrieval_enabled', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('query_logs', sa.Column('transformation_latency_ms', sa.Float(), nullable=True, server_default='0.0'))


def downgrade() -> None:
    # 1. Drop columns from query_logs table
    op.drop_column('query_logs', 'transformation_latency_ms')
    op.drop_column('query_logs', 'contextual_retrieval_enabled')
    op.drop_column('query_logs', 'parent_child_enabled')
    op.drop_column('query_logs', 'hyde_document')
    op.drop_column('query_logs', 'hyde_enabled')
    op.drop_column('query_logs', 'multi_query_count')
    op.drop_column('query_logs', 'multi_query_enabled')
    op.drop_column('query_logs', 'expanded_queries')
    op.drop_column('query_logs', 'query_expansion_enabled')
    op.drop_column('query_logs', 'rewritten_query')
    op.drop_column('query_logs', 'query_rewriting_enabled')
    op.drop_column('query_logs', 'advanced_rag_enabled')

    # 2. Drop columns from document_chunks table
    op.drop_index('ix_document_chunks_parent_chunk_id', table_name='document_chunks')
    op.drop_column('document_chunks', 'contextual_content')
    op.drop_column('document_chunks', 'is_parent')
    op.drop_column('document_chunks', 'parent_chunk_id')
