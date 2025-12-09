"""Initial schema with comprehensive models

Revision ID: 0001_initial
Revises: 
Create Date: 2025-01-01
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
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('password_hash', sa.Text(), nullable=False),
        sa.Column('first_name', sa.String(100), nullable=False),
        sa.Column('last_name', sa.String(100), nullable=False),
        sa.Column('is_verified', sa.Boolean(), nullable=False, default=False),
        sa.Column('verification_code', sa.String(10), nullable=True),
        sa.Column('verification_expires_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('verified_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('last_login_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('password_changed_at', sa.TIMESTAMP(timezone=True), nullable=True),
    )
    op.create_index('idx_users_email', 'users', ['email'], unique=True)

    # Create session_status enum
    op.execute("CREATE TYPE sessionstatus AS ENUM ('active', 'expired', 'suspended', 'completed')")
    
    # Create sessions table
    op.create_table(
        'sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('recipient_email', sa.String(255), nullable=False),
        sa.Column('status', sa.Enum('active', 'expired', 'suspended', 'completed', name='sessionstatus'), nullable=False),
        sa.Column('dh_params', sa.JSON(), nullable=True),
        sa.Column('aes_key_encrypted', sa.Text(), nullable=True),
        sa.Column('half_inband_hash', sa.Text(), nullable=True),
        sa.Column('half_oob_hash', sa.Text(), nullable=True),
        sa.Column('document_name', sa.String(255), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('expires_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('last_accessed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('rekeyed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('suspended_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('suspension_reason', sa.Text(), nullable=True),
    )
    op.create_index('idx_sessions_owner_status', 'sessions', ['owner_id', 'status'])
    op.create_index('idx_sessions_expires', 'sessions', ['expires_at'])

    # Create share_status enum
    op.execute("CREATE TYPE sharestatus AS ENUM ('pending', 'delivered', 'failed')")
    
    # Create key_shares table
    op.create_table(
        'key_shares',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('share_type', sa.String(20), nullable=False),
        sa.Column('delivery_method', sa.String(50), nullable=False),
        sa.Column('recipient_email', sa.String(255), nullable=True),
        sa.Column('status', sa.Enum('pending', 'delivered', 'failed', name='sharestatus'), nullable=False, default='pending'),
        sa.Column('delivered_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('delivery_error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
    )
    op.create_index('idx_key_shares_session', 'key_shares', ['session_id'])

    # Create agent_action_type enum
    op.execute("CREATE TYPE agentactiontype AS ENUM ('suspend_session', 'rekey_session', 'notify_owner', 'block_access')")
    
    # Create action_status enum
    op.execute("CREATE TYPE actionstatus AS ENUM ('pending', 'completed', 'failed')")
    
    # Create agent_actions table
    op.create_table(
        'agent_actions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('action_type', sa.Enum('suspend_session', 'rekey_session', 'notify_owner', 'block_access', name='agentactiontype'), nullable=False),
        sa.Column('risk_score', sa.Float(), nullable=False),
        sa.Column('rationale', sa.Text(), nullable=False),
        sa.Column('status', sa.Enum('pending', 'completed', 'failed', name='actionstatus'), nullable=False),
        sa.Column('triggered_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
        sa.Column('completed_at', sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
    )
    op.create_index('idx_agent_actions_session', 'agent_actions', ['session_id'])
    op.create_index('idx_agent_actions_status', 'agent_actions', ['status'])

    # Create audit_logs table
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('action', sa.String(100), nullable=False),
        sa.Column('resource_type', sa.String(50), nullable=True),
        sa.Column('resource_id', sa.String(100), nullable=True),
        sa.Column('details', sa.JSON(), nullable=True),
        sa.Column('ip_address', sa.String(45), nullable=True),
        sa.Column('user_agent', sa.Text(), nullable=True),
        sa.Column('timestamp', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
    )
    op.create_index('idx_audit_logs_user_action', 'audit_logs', ['user_id', 'action'])
    op.create_index('idx_audit_logs_timestamp', 'audit_logs', ['timestamp'])

    # Create encrypted_files table
    op.create_table(
        'encrypted_files',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('sessions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('original_name', sa.String(255), nullable=False),
        sa.Column('file_path', sa.Text(), nullable=False),
        sa.Column('file_size', sa.BigInteger(), nullable=False),
        sa.Column('content_type', sa.String(100), nullable=True),
        sa.Column('checksum', sa.String(64), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
    )
    op.create_index('idx_encrypted_files_session', 'encrypted_files', ['session_id'])


def downgrade():
    op.drop_table('encrypted_files')
    op.drop_table('audit_logs')
    op.drop_table('agent_actions')
    op.drop_table('key_shares')
    op.drop_table('sessions')
    op.drop_table('users')
    
    # Drop enums
    op.execute("DROP TYPE IF EXISTS actionstatus")
    op.execute("DROP TYPE IF EXISTS agentactiontype")
    op.execute("DROP TYPE IF EXISTS sharestatus")
    op.execute("DROP TYPE IF EXISTS sessionstatus")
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
