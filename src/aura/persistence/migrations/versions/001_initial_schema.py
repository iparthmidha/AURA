"""Initial schema for memories, reminders, settings, and audit events

Revision ID: 001_initial_schema
Revises: 
Create Date: 2026-08-23 00:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'memories',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('category', sa.String(length=32), nullable=False, index=True),
        sa.Column('topic', sa.String(length=128), nullable=False, index=True),
        sa.Column('value', sa.Text(), nullable=False),
        sa.Column('context_summary', sa.Text(), nullable=True),
        sa.Column('user_explicit', sa.Boolean(), nullable=False, default=True),
        sa.Column('confidence', sa.Float(), nullable=False, default=1.0),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, default=False, index=True),
    )

    op.create_table(
        'reminders',
        sa.Column('id', sa.String(length=36), primary_key=True),
        sa.Column('reminder_type', sa.String(length=16), nullable=False, index=True),
        sa.Column('title', sa.Text(), nullable=False),
        sa.Column('due_at', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False, index=True),
        sa.Column('fired_at', sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        'settings',
        sa.Column('key', sa.String(length=64), primary_key=True),
        sa.Column('value_json', sa.Text(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        'audit_events',
        sa.Column('id', sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column('timestamp', sa.String(length=36), nullable=False, index=True),
        sa.Column('action_id', sa.String(length=64), nullable=False, index=True),
        sa.Column('tool_name', sa.String(length=64), nullable=False, index=True),
        sa.Column('category', sa.String(length=32), nullable=False),
        sa.Column('args_summary', sa.Text(), nullable=False),
        sa.Column('confirmation_required', sa.Boolean(), nullable=False, default=False),
        sa.Column('confirmation_approved', sa.Boolean(), nullable=True),
        sa.Column('execution_success', sa.Boolean(), nullable=False, default=False),
        sa.Column('verified_success', sa.Boolean(), nullable=False, default=False),
        sa.Column('error_message', sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table('audit_events')
    op.drop_table('settings')
    op.drop_table('reminders')
    op.drop_table('memories')
