"""premium platform and research operations tables

Revision ID: 011_premium_platform
Revises: 010_advanced_rag
Create Date: 2026-09-16 22:50:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '011_premium_platform'
down_revision: Union[str, None] = '010_advanced_rag'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Create api_keys table
    op.create_table(
        'api_keys',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('key_prefix', sa.String(length=16), nullable=False, server_default='rf_live_'),
        sa.Column('key_hash', sa.String(length=256), nullable=False),
        sa.Column('is_revoked', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('last_used_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_api_keys_workspace_id', 'api_keys', ['workspace_id'], unique=False)
    op.create_index('ix_api_keys_user_id', 'api_keys', ['user_id'], unique=False)
    op.create_index('ix_api_keys_key_hash', 'api_keys', ['key_hash'], unique=False)

    # 2. Create collections table
    op.create_table(
        'collections',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_collections_workspace_id', 'collections', ['workspace_id'], unique=False)

    # Add collection_id to documents table
    op.add_column('documents', sa.Column('collection_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('collections.id', ondelete='SET NULL'), nullable=True))
    op.create_index('ix_documents_collection_id', 'documents', ['collection_id'], unique=False)

    # 3. Create saved_searches table
    op.create_table(
        'saved_searches',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('query', sa.Text(), nullable=False),
        sa.Column('retrieval_strategy', sa.String(length=50), nullable=False, server_default='hybrid'),
        sa.Column('reranking_enabled', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('compression_enabled', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('verification_enabled', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('advanced_rag_config', sa.JSON(), nullable=True),
        sa.Column('collection_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('collections.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_saved_searches_workspace_id', 'saved_searches', ['workspace_id'], unique=False)
    op.create_index('ix_saved_searches_user_id', 'saved_searches', ['user_id'], unique=False)
    op.create_index('ix_saved_searches_collection_id', 'saved_searches', ['collection_id'], unique=False)

    # 4. Create feedback table
    op.create_table(
        'feedback',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('query_log_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('query_logs.id', ondelete='SET NULL'), nullable=True),
        sa.Column('conversation_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('conversations.id', ondelete='SET NULL'), nullable=True),
        sa.Column('message_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('messages.id', ondelete='SET NULL'), nullable=True),
        sa.Column('rating', sa.String(length=20), nullable=False),
        sa.Column('reason', sa.String(length=100), nullable=True),
        sa.Column('comment', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_feedback_workspace_id', 'feedback', ['workspace_id'], unique=False)
    op.create_index('ix_feedback_user_id', 'feedback', ['user_id'], unique=False)
    op.create_index('ix_feedback_query_log_id', 'feedback', ['query_log_id'], unique=False)
    op.create_index('ix_feedback_conversation_id', 'feedback', ['conversation_id'], unique=False)
    op.create_index('ix_feedback_message_id', 'feedback', ['message_id'], unique=False)

    # 5. Create experiments and experiment_runs tables
    op.create_table(
        'experiments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('hypothesis', sa.Text(), nullable=True),
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_datasets.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='CREATED'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_experiments_workspace_id', 'experiments', ['workspace_id'], unique=False)
    op.create_index('ix_experiments_dataset_id', 'experiments', ['dataset_id'], unique=False)

    op.create_table(
        'experiment_runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('experiment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('experiments.id', ondelete='CASCADE'), nullable=False),
        sa.Column('evaluation_run_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_runs.id', ondelete='CASCADE'), nullable=True),
        sa.Column('configuration', sa.JSON(), nullable=False),
        sa.Column('parameters', sa.JSON(), nullable=False),
        sa.Column('model_versions', sa.JSON(), nullable=False),
        sa.Column('metrics', sa.JSON(), nullable=False),
        sa.Column('reproducibility_fingerprint', sa.String(length=256), nullable=False, server_default=''),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='PENDING'),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_experiment_runs_experiment_id', 'experiment_runs', ['experiment_id'], unique=False)
    op.create_index('ix_experiment_runs_evaluation_run_id', 'experiment_runs', ['evaluation_run_id'], unique=False)

    # Add experiment_id, cache_hit, cache_type to query_logs table
    op.add_column('query_logs', sa.Column('experiment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('experiments.id', ondelete='SET NULL'), nullable=True))
    op.add_column('query_logs', sa.Column('cache_hit', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('query_logs', sa.Column('cache_type', sa.String(length=20), nullable=True, server_default='miss'))
    op.create_index('ix_query_logs_experiment_id', 'query_logs', ['experiment_id'], unique=False)

    # 6. Create research_evidence and reproducibility_snapshots tables
    op.create_table(
        'research_evidence',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('experiment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('experiments.id', ondelete='SET NULL'), nullable=True),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('research_question', sa.Text(), nullable=False),
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_datasets.id', ondelete='SET NULL'), nullable=True),
        sa.Column('dataset_version', sa.Integer(), nullable=True),
        sa.Column('dataset_fingerprint', sa.String(length=256), nullable=True),
        sa.Column('configuration', sa.JSON(), nullable=False),
        sa.Column('metrics', sa.JSON(), nullable=False),
        sa.Column('observation', sa.Text(), nullable=False),
        sa.Column('limitation', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_research_evidence_workspace_id', 'research_evidence', ['workspace_id'], unique=False)
    op.create_index('ix_research_evidence_experiment_id', 'research_evidence', ['experiment_id'], unique=False)
    op.create_index('ix_research_evidence_dataset_id', 'research_evidence', ['dataset_id'], unique=False)

    op.create_table(
        'reproducibility_snapshots',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('experiment_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('experiments.id', ondelete='SET NULL'), nullable=True),
        sa.Column('fingerprint', sa.String(length=256), nullable=False),
        sa.Column('software_version', sa.String(length=50), nullable=False, server_default='13.0.0'),
        sa.Column('configuration', sa.JSON(), nullable=False),
        sa.Column('model_versions', sa.JSON(), nullable=False),
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_datasets.id', ondelete='SET NULL'), nullable=True),
        sa.Column('dataset_version', sa.Integer(), nullable=True),
        sa.Column('dataset_fingerprint', sa.String(length=256), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_reproducibility_snapshots_workspace_id', 'reproducibility_snapshots', ['workspace_id'], unique=False)
    op.create_index('ix_reproducibility_snapshots_experiment_id', 'reproducibility_snapshots', ['experiment_id'], unique=False)
    op.create_index('ix_reproducibility_snapshots_fingerprint', 'reproducibility_snapshots', ['fingerprint'], unique=False)

    # 7. Create cache_entries table
    op.create_table(
        'cache_entries',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('collection_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('collections.id', ondelete='CASCADE'), nullable=True),
        sa.Column('config_fingerprint', sa.String(length=256), nullable=False),
        sa.Column('query_text', sa.Text(), nullable=False),
        sa.Column('query_vector', sa.JSON(), nullable=True),
        sa.Column('response_json', sa.JSON(), nullable=False),
        sa.Column('hit_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('cache_type', sa.String(length=20), nullable=False, server_default='exact'),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index('ix_cache_entries_workspace_id', 'cache_entries', ['workspace_id'], unique=False)
    op.create_index('ix_cache_entries_collection_id', 'cache_entries', ['collection_id'], unique=False)
    op.create_index('ix_cache_entries_config_fingerprint', 'cache_entries', ['config_fingerprint'], unique=False)
    op.create_index('ix_cache_entries_expires_at', 'cache_entries', ['expires_at'], unique=False)


def downgrade() -> None:
    # Drop cache_entries
    op.drop_index('ix_cache_entries_expires_at', table_name='cache_entries')
    op.drop_index('ix_cache_entries_config_fingerprint', table_name='cache_entries')
    op.drop_index('ix_cache_entries_collection_id', table_name='cache_entries')
    op.drop_index('ix_cache_entries_workspace_id', table_name='cache_entries')
    op.drop_table('cache_entries')

    # Drop reproducibility_snapshots
    op.drop_index('ix_reproducibility_snapshots_fingerprint', table_name='reproducibility_snapshots')
    op.drop_index('ix_reproducibility_snapshots_experiment_id', table_name='reproducibility_snapshots')
    op.drop_index('ix_reproducibility_snapshots_workspace_id', table_name='reproducibility_snapshots')
    op.drop_table('reproducibility_snapshots')

    # Drop research_evidence
    op.drop_index('ix_research_evidence_dataset_id', table_name='research_evidence')
    op.drop_index('ix_research_evidence_experiment_id', table_name='research_evidence')
    op.drop_index('ix_research_evidence_workspace_id', table_name='research_evidence')
    op.drop_table('research_evidence')

    # Drop query_logs columns
    op.drop_index('ix_query_logs_experiment_id', table_name='query_logs')
    op.drop_column('query_logs', 'cache_type')
    op.drop_column('query_logs', 'cache_hit')
    op.drop_column('query_logs', 'experiment_id')

    # Drop experiment_runs and experiments
    op.drop_index('ix_experiment_runs_evaluation_run_id', table_name='experiment_runs')
    op.drop_index('ix_experiment_runs_experiment_id', table_name='experiment_runs')
    op.drop_table('experiment_runs')

    op.drop_index('ix_experiments_dataset_id', table_name='experiments')
    op.drop_index('ix_experiments_workspace_id', table_name='experiments')
    op.drop_table('experiments')

    # Drop feedback
    op.drop_index('ix_feedback_message_id', table_name='feedback')
    op.drop_index('ix_feedback_conversation_id', table_name='feedback')
    op.drop_index('ix_feedback_query_log_id', table_name='feedback')
    op.drop_index('ix_feedback_user_id', table_name='feedback')
    op.drop_index('ix_feedback_workspace_id', table_name='feedback')
    op.drop_table('feedback')

    # Drop saved_searches
    op.drop_index('ix_saved_searches_collection_id', table_name='saved_searches')
    op.drop_index('ix_saved_searches_user_id', table_name='saved_searches')
    op.drop_index('ix_saved_searches_workspace_id', table_name='saved_searches')
    op.drop_table('saved_searches')

    # Drop documents.collection_id
    op.drop_index('ix_documents_collection_id', table_name='documents')
    op.drop_column('documents', 'collection_id')

    # Drop collections
    op.drop_index('ix_collections_workspace_id', table_name='collections')
    op.drop_table('collections')

    # Drop api_keys
    op.drop_index('ix_api_keys_key_hash', table_name='api_keys')
    op.drop_index('ix_api_keys_user_id', table_name='api_keys')
    op.drop_index('ix_api_keys_workspace_id', table_name='api_keys')
    op.drop_table('api_keys')
