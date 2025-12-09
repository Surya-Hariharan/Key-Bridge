"""Production schema with all spec fields

Revision ID: 0002_production_schema
Revises: 0001_initial
Create Date: 2025-12-09
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '0002_production_schema'
down_revision = '0001_initial'
branch_labels = None
depends_on = None


def upgrade():
    # Modify dh_sessions to add recipient_email, finished_at, file_id, and new indexes
    op.add_column('dh_sessions', sa.Column('recipient_email', sa.String(length=255), nullable=True))
    op.add_column('dh_sessions', sa.Column('finished_at', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('dh_sessions', sa.Column('file_id', postgresql.UUID(as_uuid=True), nullable=True))
    
    # Update status column to wider varchar
    op.alter_column('dh_sessions', 'status', type_=sa.String(length=32))
    
    # Backfill recipient_email from existing data if needed (use placeholder)
    op.execute("UPDATE dh_sessions SET recipient_email = 'unknown@example.com' WHERE recipient_email IS NULL")
    op.alter_column('dh_sessions', 'recipient_email', nullable=False)
    
    # Make initiator_id nullable
    op.alter_column('dh_sessions', 'initiator_id', nullable=True)
    
    # Add new indexes
    op.create_index('idx_dh_session_initiator', 'dh_sessions', ['initiator_id'])
    op.create_index('idx_dh_session_recipient', 'dh_sessions', ['recipient_email'])
    op.create_index('idx_dh_session_created', 'dh_sessions', ['created_at'])
    
    # Modify oob_tokens to add new fields
    op.add_column('oob_tokens', sa.Column('token_blob_ref', sa.Text(), nullable=True))
    op.add_column('oob_tokens', sa.Column('s_b_ciphertext_ref', sa.Text(), nullable=True))
    op.add_column('oob_tokens', sa.Column('s_b_nonce', sa.Text(), nullable=True))
    op.add_column('oob_tokens', sa.Column('delivered', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('oob_tokens', sa.Column('status', sa.String(length=32), nullable=True))
    op.add_column('oob_tokens', sa.Column('link_code', sa.String(length=64), nullable=True))
    
    # Backfill status based on existing data
    op.execute("""
        UPDATE oob_tokens 
        SET status = CASE 
            WHEN revoked THEN 'revoked'
            WHEN used_at IS NOT NULL THEN 'used'
            WHEN delivered_at IS NOT NULL THEN 'delivered'
            ELSE 'pending'
        END
        WHERE status IS NULL
    """)
    op.alter_column('oob_tokens', 'status', nullable=False)
    
    # Add status index
    op.create_index('idx_oob_status', 'oob_tokens', ['status'])
    
    # Modify encrypted_files to add session_id, ciphertext_sha256, decrypted_at, download_count
    op.add_column('encrypted_files', sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('encrypted_files', sa.Column('ciphertext_sha256', sa.Text(), nullable=True))
    op.add_column('encrypted_files', sa.Column('decrypted_at', sa.TIMESTAMP(timezone=True), nullable=True))
    op.add_column('encrypted_files', sa.Column('download_count', sa.Integer(), server_default=sa.text('0'), nullable=False))
    
    # Make aad nullable
    op.alter_column('encrypted_files', 'aad', nullable=True)
    
    # Make owner_id nullable
    op.alter_column('encrypted_files', 'owner_id', nullable=True)
    
    # Backfill ciphertext_sha256 with placeholder
    op.execute("UPDATE encrypted_files SET ciphertext_sha256 = '0000000000000000000000000000000000000000000000000000000000000000' WHERE ciphertext_sha256 IS NULL")
    op.alter_column('encrypted_files', 'ciphertext_sha256', nullable=False)
    
    # Add foreign key for session_id
    op.create_foreign_key('fk_encrypted_files_session', 'encrypted_files', 'dh_sessions', ['session_id'], ['id'])
    
    # Add session index
    op.create_index('idx_encrypted_file_session', 'encrypted_files', ['session_id'])
    
    # Add foreign key for file_id in dh_sessions (after encrypted_files is ready)
    op.create_foreign_key('fk_dh_sessions_file', 'dh_sessions', 'encrypted_files', ['file_id'], ['id'])
    
    # Create audit_log table
    op.create_table(
        'audit_log',
        sa.Column('id', sa.Integer(), autoincrement=True, primary_key=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('dh_sessions.id'), nullable=True),
        sa.Column('event_type', sa.String(length=64), nullable=False),
        sa.Column('actor', sa.String(length=64), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('timestamp', sa.TIMESTAMP(timezone=True), nullable=False, server_default=sa.text('now()')),
    )
    op.create_index('idx_audit_session', 'audit_log', ['session_id'])
    op.create_index('idx_audit_event_type', 'audit_log', ['event_type'])


def downgrade():
    # Drop audit_log
    op.drop_index('idx_audit_event_type', table_name='audit_log')
    op.drop_index('idx_audit_session', table_name='audit_log')
    op.drop_table('audit_log')
    
    # Remove encrypted_files changes
    op.drop_constraint('fk_dh_sessions_file', 'dh_sessions', type_='foreignkey')
    op.drop_index('idx_encrypted_file_session', table_name='encrypted_files')
    op.drop_constraint('fk_encrypted_files_session', 'encrypted_files', type_='foreignkey')
    op.drop_column('encrypted_files', 'download_count')
    op.drop_column('encrypted_files', 'decrypted_at')
    op.drop_column('encrypted_files', 'ciphertext_sha256')
    op.drop_column('encrypted_files', 'session_id')
    op.alter_column('encrypted_files', 'aad', nullable=False)
    op.alter_column('encrypted_files', 'owner_id', nullable=False)
    
    # Remove oob_tokens changes
    op.drop_index('idx_oob_status', table_name='oob_tokens')
    op.drop_column('oob_tokens', 'link_code')
    op.drop_column('oob_tokens', 'status')
    op.drop_column('oob_tokens', 'delivered')
    op.drop_column('oob_tokens', 's_b_nonce')
    op.drop_column('oob_tokens', 's_b_ciphertext_ref')
    op.drop_column('oob_tokens', 'token_blob_ref')
    
    # Remove dh_sessions changes
    op.drop_index('idx_dh_session_created', table_name='dh_sessions')
    op.drop_index('idx_dh_session_recipient', table_name='dh_sessions')
    op.drop_index('idx_dh_session_initiator', table_name='dh_sessions')
    op.alter_column('dh_sessions', 'initiator_id', nullable=False)
    op.alter_column('dh_sessions', 'status', type_=sa.String(length=16))
    op.drop_column('dh_sessions', 'file_id')
    op.drop_column('dh_sessions', 'finished_at')
    op.drop_column('dh_sessions', 'recipient_email')
