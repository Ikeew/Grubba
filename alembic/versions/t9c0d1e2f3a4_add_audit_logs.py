"""Add audit_logs table (system-wide activity log for admin reports) + backfill

Revision ID: t9c0d1e2f3a4
Revises: s8b9c0d1e2f3
Branch Labels: None
Depends On: None

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = 't9c0d1e2f3a4'
down_revision: Union[str, None] = 's8b9c0d1e2f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('user_name', sa.String(255), nullable=True),
        sa.Column('action', sa.String(30), nullable=False),
        sa.Column('entity_type', sa.String(30), nullable=False),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('entity_label', sa.String(255), nullable=True),
        sa.Column('record_type', sa.String(30), nullable=True),
        sa.Column('record_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('record_reference', sa.String(100), nullable=True),
        sa.Column('client_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('client_name', sa.String(255), nullable=True),
        sa.Column('field_name', sa.String(100), nullable=True),
        sa.Column('old_value', sa.Text(), nullable=True),
        sa.Column('new_value', sa.Text(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
    )
    op.create_index('ix_audit_logs_created_at', 'audit_logs', ['created_at'])
    op.create_index('ix_audit_logs_user_id', 'audit_logs', ['user_id'])
    op.create_index('ix_audit_logs_action', 'audit_logs', ['action'])
    op.create_index('ix_audit_logs_entity_type', 'audit_logs', ['entity_type'])
    op.create_index('ix_audit_logs_record_type', 'audit_logs', ['record_type'])
    op.create_index('ix_audit_logs_record_id', 'audit_logs', ['record_id'])
    op.create_index('ix_audit_logs_client_id', 'audit_logs', ['client_id'])
    op.create_index('ix_audit_logs_created_at_action', 'audit_logs', ['created_at', 'action'])

    # Backfill from the per-record field history so the report starts with data.
    # update_history.record_type stores enum NAMES ('import_' for imports).
    for rt_name, rt_value, table, fk in (
        ('export', 'export', 'export_records', 'export_record_id'),
        ('import_', 'import', 'import_records', 'import_record_id'),
        ('deconsolidation', 'deconsolidation', 'deconsolidation_records', 'deconsolidation_record_id'),
    ):
        op.execute(
            f"""
            INSERT INTO audit_logs (
                id, created_at, user_id, user_name, action, entity_type, entity_id, entity_label,
                record_type, record_id, record_reference, client_id, client_name,
                field_name, old_value, new_value, description
            )
            SELECT
                uh.id, uh.created_at, uh.changed_by_id, u.full_name,
                CASE uh.field_name
                    WHEN 'status' THEN 'status_change'
                    WHEN 'billing_completed' THEN 'billing'
                    ELSE 'update'
                END,
                '{rt_value}', r.id, r.reference,
                '{rt_value}', r.id, r.reference, c.id, c.name,
                uh.field_name, uh.old_value, uh.new_value,
                COALESCE(uh.description, 'Migrado do histórico de alterações')
            FROM update_history uh
            JOIN {table} r ON r.id = uh.{fk}
            LEFT JOIN clients c ON c.id = r.client_id
            LEFT JOIN users u ON u.id = uh.changed_by_id
            WHERE uh.record_type::text = '{rt_name}'
            """
        )


def downgrade() -> None:
    op.drop_index('ix_audit_logs_created_at_action', table_name='audit_logs')
    op.drop_index('ix_audit_logs_client_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_record_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_record_type', table_name='audit_logs')
    op.drop_index('ix_audit_logs_entity_type', table_name='audit_logs')
    op.drop_index('ix_audit_logs_action', table_name='audit_logs')
    op.drop_index('ix_audit_logs_user_id', table_name='audit_logs')
    op.drop_index('ix_audit_logs_created_at', table_name='audit_logs')
    op.drop_table('audit_logs')
