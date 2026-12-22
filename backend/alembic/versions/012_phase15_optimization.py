"""phase15 database optimization indexes

Revision ID: 012_phase15_optimization
Revises: 011_premium_platform
Create Date: 2026-09-17 11:30:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '012_phase15_optimization'
down_revision: Union[str, None] = '011_premium_platform'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # High-frequency workspace filtering and query optimization indexes
    op.create_index('idx_documents_ws_created', 'documents', ['workspace_id', 'created_at'])
    op.create_index('idx_chunks_ws_doc', 'document_chunks', ['workspace_id', 'document_id'])
    op.create_index('idx_convs_ws_updated', 'conversations', ['workspace_id', 'updated_at'])
    op.create_index('idx_messages_conv_created', 'messages', ['conversation_id', 'created_at'])
    op.create_index('idx_query_logs_ws_created', 'query_logs', ['workspace_id', 'created_at'])
    op.create_index('idx_eval_runs_ws_dataset', 'evaluation_runs', ['workspace_id', 'dataset_id'])
    op.create_index('idx_cache_ws_fp_exp', 'cache_entries', ['workspace_id', 'config_fingerprint', 'expires_at'])
    op.create_index('idx_api_keys_ws_hash', 'api_keys', ['workspace_id', 'key_hash'])
    op.create_index('idx_collections_ws', 'collections', ['workspace_id'])
    op.create_index('idx_saved_searches_ws', 'saved_searches', ['workspace_id'])


def downgrade() -> None:
    op.drop_index('idx_saved_searches_ws', table_name='saved_searches')
    op.drop_index('idx_collections_ws', table_name='collections')
    op.drop_index('idx_api_keys_ws_hash', table_name='api_keys')
    op.drop_index('idx_cache_ws_fp_exp', table_name='cache_entries')
    op.drop_index('idx_eval_runs_ws_dataset', table_name='evaluation_runs')
    op.drop_index('idx_query_logs_ws_created', table_name='query_logs')
    op.drop_index('idx_messages_conv_created', table_name='messages')
    op.drop_index('idx_convs_ws_updated', table_name='conversations')
    op.drop_index('idx_chunks_ws_doc', table_name='document_chunks')
    op.drop_index('idx_documents_ws_created', table_name='documents')
