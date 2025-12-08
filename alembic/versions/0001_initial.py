"""Initial schema with UUIDs and TZ timestamps

Revision ID: 0001_initial
Revises: 
Create Date: 2025-12-07
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(length=255), nullable=False, unique=True),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('verified', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False),
    )

    op.create_table(
        'dh_sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('initiator_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('responder_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('initiator_pub', sa.Text(), nullable=True),
        sa.Column('responder_pub', sa.Text(), nullable=True),
        sa.Column('vrh_tag', sa.Text(), nullable=True),
        sa.Column('s_a_enc_ref', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
    )
    op.create_index('idx_dh_session_status', 'dh_sessions', ['status'])

    op.create_table(
        'oob_tokens',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('dh_session_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('dh_sessions.id'), nullable=False),
        sa.Column('token_blob', sa.Text(), nullable=False),
        sa.Column('envelope_key', sa.Text(), nullable=False),
        sa.Column('recipient_email', sa.String(length=255), nullable=False),
        sa.Column('issued_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('expiry_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('delivered_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('used_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('revoked', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('signature_kid', sa.String(length=64), nullable=False),
        sa.Column('delivered_via', sa.String(length=32), nullable=True),
    )
    op.create_index('idx_oob_recipient', 'oob_tokens', ['recipient_email'])
    op.create_index('idx_oob_session', 'oob_tokens', ['dh_session_id'])

    op.create_table(
        'encrypted_files',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('file_path', sa.Text(), nullable=False),
        sa.Column('aead_nonce', sa.Text(), nullable=False),
        sa.Column('aad', sa.Text(), nullable=False),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=True),
    )


def downgrade():
    op.drop_index('idx_oob_session', table_name='oob_tokens')
    op.drop_index('idx_oob_recipient', table_name='oob_tokens')
    op.drop_table('oob_tokens')
    op.drop_index('idx_dh_session_status', table_name='dh_sessions')
    op.drop_table('dh_sessions')
    op.drop_table('encrypted_files')
    op.drop_table('users')
