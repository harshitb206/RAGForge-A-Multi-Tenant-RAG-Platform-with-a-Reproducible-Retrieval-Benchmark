"""evaluation lab tables

Revision ID: 009_evaluation_lab
Revises: 008_compression_verification
Create Date: 2026-09-16 22:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '009_evaluation_lab'
down_revision: Union[str, None] = '008_compression_verification'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. evaluation_datasets
    op.create_table(
        'evaluation_datasets',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('is_archived', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_evaluation_datasets_workspace_id', 'evaluation_datasets', ['workspace_id'])

    # 2. evaluation_questions
    op.create_table(
        'evaluation_questions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_datasets.id', ondelete='CASCADE'), nullable=False),
        sa.Column('query_text', sa.Text(), nullable=False),
        sa.Column('expected_query_type', sa.String(length=50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_evaluation_questions_dataset_id', 'evaluation_questions', ['dataset_id'])

    # 3. evaluation_ground_truths
    op.create_table(
        'evaluation_ground_truths',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('question_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_questions.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('ground_truth_chunk_ids', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='[]'),
        sa.Column('ground_truth_document_ids', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='[]'),
        sa.Column('ground_truth_text_snippets', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='[]'),
        sa.Column('expected_answer', sa.Text(), nullable=True),
        sa.Column('relevance_grades', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_evaluation_ground_truths_question_id', 'evaluation_ground_truths', ['question_id'])

    # 4. evaluation_runs
    op.create_table(
        'evaluation_runs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('workspaces.id', ondelete='CASCADE'), nullable=False),
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_datasets.id', ondelete='CASCADE'), nullable=False),
        sa.Column('dataset_version', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='PENDING'),
        sa.Column('config_snapshot', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('models_snapshot', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('reproducibility_fingerprint', sa.String(length=64), nullable=False),
        sa.Column('total_questions', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('completed_questions', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('failed_questions', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('progress_percentage', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('summary_metrics', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_evaluation_runs_workspace_id', 'evaluation_runs', ['workspace_id'])
    op.create_index('ix_evaluation_runs_dataset_id', 'evaluation_runs', ['dataset_id'])
    op.create_index('ix_evaluation_runs_status', 'evaluation_runs', ['status'])
    op.create_index('ix_evaluation_runs_fingerprint', 'evaluation_runs', ['reproducibility_fingerprint'])

    # 5. evaluation_results
    op.create_table(
        'evaluation_results',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('run_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_runs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('question_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('evaluation_questions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('matching_method', sa.String(length=50), nullable=False, server_default='chunk_id'),
        sa.Column('retrieval_metrics', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('faithfulness_metrics', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('answer_relevance_metrics', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('stage_latencies', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('total_latency_ms', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('retrieved_chunks_snapshot', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='[]'),
        sa.Column('generated_answer', sa.Text(), nullable=True),
        sa.Column('is_failed', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('error_details', postgresql.JSON(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    )
    op.create_index('ix_evaluation_results_run_id', 'evaluation_results', ['run_id'])
    op.create_index('ix_evaluation_results_question_id', 'evaluation_results', ['question_id'])


def downgrade() -> None:
    op.drop_table('evaluation_results')
    op.drop_table('evaluation_runs')
    op.drop_table('evaluation_ground_truths')
    op.drop_table('evaluation_questions')
    op.drop_table('evaluation_datasets')
