from datetime import datetime
import enum
import uuid as uuid_lib
from sqlalchemy import Column, String, Boolean, Text, TIMESTAMP, ForeignKey, Index, Integer, JSON, TypeDecorator
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import declarative_base
from sqlalchemy import text as sa_text

# Custom UUID type that works with both SQLite and PostgreSQL
class UUID(TypeDecorator):
	"""Platform-independent UUID type.
	Uses PostgreSQL's UUID type, otherwise uses CHAR(36), storing as string.
	"""
	impl = String
	cache_ok = True

	def load_dialect_impl(self, dialect):
		if dialect.name == 'postgresql':
			return dialect.type_descriptor(PG_UUID(as_uuid=True))
		else:
			return dialect.type_descriptor(String(36))

	def process_bind_param(self, value, dialect):
		if value is None:
			return value
		elif dialect.name == 'postgresql':
			return value
		else:
			if isinstance(value, uuid_lib.UUID):
				return str(value)
			return value

	def process_result_value(self, value, dialect):
		if value is None:
			return value
		else:
			if not isinstance(value, uuid_lib.UUID):
				value = uuid_lib.UUID(value)
			return value

Base = declarative_base()

class User(Base):
	__tablename__ = "users"
	id = Column(UUID(), primary_key=True)
	email = Column(String(255), unique=True, nullable=False)
	password_hash = Column(String(255), nullable=False)
	verified = Column(Boolean, default=False)
	created_at = Column(TIMESTAMP(timezone=True), nullable=False)

class SessionStatus(enum.Enum):
	pending = "pending"
	token_created = "token_created"
	delivered = "delivered"
	complete = "complete"
	expired = "expired"

class DHSession(Base):
	__tablename__ = "dh_sessions"
	id = Column(UUID(), primary_key=True)
	initiator_id = Column(UUID(), ForeignKey("users.id"), nullable=True)
	recipient_email = Column(String(255), nullable=False)
	status = Column(String(32), nullable=False)  # pending, token_created, delivered, complete, expired
	initiator_pub = Column(Text, nullable=True)  # A_pub (base64)
	responder_pub = Column(Text, nullable=True)  # B_pub (base64)
	vrh_tag = Column(Text, nullable=True)
	s_a_enc_ref = Column(Text, nullable=True)  # S_A encrypted with MASTER_KEY
	expires_at = Column(TIMESTAMP(timezone=True), nullable=False)
	created_at = Column(TIMESTAMP(timezone=True), nullable=False)
	finished_at = Column(TIMESTAMP(timezone=True), nullable=True)
	file_id = Column(UUID(), ForeignKey("encrypted_files.id"), nullable=True)
	__table_args__ = (
		Index("idx_dh_session_status", "status"),
		Index("idx_dh_session_initiator", "initiator_id"),
		Index("idx_dh_session_recipient", "recipient_email"),
		Index("idx_dh_session_created", "created_at"),
	)

class TokenStatus(enum.Enum):
	pending = "pending"
	delivered = "delivered"
	used = "used"
	revoked = "revoked"
	expired = "expired"
	error = "error"

class OOBToken(Base):
	__tablename__ = "oob_tokens"
	id = Column(UUID(), primary_key=True)  # token_id
	dh_session_id = Column(UUID(), ForeignKey("dh_sessions.id"), nullable=False)
	token_blob = Column(Text, nullable=False)  # compact JWS
	token_blob_ref = Column(Text, nullable=True)  # optional storage pointer
	signature_kid = Column(String(64), nullable=False)
	s_b_ciphertext_ref = Column(Text, nullable=True)  # storage ref to encrypted S_B
	s_b_nonce = Column(Text, nullable=True)  # nonce for S_B decryption
	envelope_key = Column(Text, nullable=False)  # key to decrypt S_B envelope
	recipient_email = Column(String(255), nullable=False)
	issued_at = Column(TIMESTAMP(timezone=True), nullable=False)
	expiry_at = Column(TIMESTAMP(timezone=True), nullable=False)
	delivered = Column(Boolean, default=False)
	delivered_at = Column(TIMESTAMP(timezone=True), nullable=True)
	used_at = Column(TIMESTAMP(timezone=True), nullable=True)
	status = Column(String(32), nullable=False)  # pending, delivered, used, revoked, expired, error
	link_code = Column(String(64), nullable=True)  # one-time link code for email
	delivered_via = Column(String(32), nullable=True)
	__table_args__ = (
		Index("idx_oob_recipient", "recipient_email"),
		Index("idx_oob_session", "dh_session_id"),
		Index("idx_oob_status", "status"),
	)

class EncryptedFile(Base):
	__tablename__ = "encrypted_files"
	id = Column(UUID(), primary_key=True)  # file_id
	session_id = Column(UUID(), ForeignKey("dh_sessions.id"), nullable=False)
	owner_id = Column(UUID(), ForeignKey("users.id"), nullable=True)
	file_path = Column(Text, nullable=False)  # storage path
	aead_nonce = Column(Text, nullable=False)  # nonce for AES-GCM
	aad = Column(Text, nullable=True)  # additional authenticated data
	ciphertext_sha256 = Column(Text, nullable=False)  # SHA-256 of ciphertext for integrity
	created_at = Column(TIMESTAMP(timezone=True), nullable=False)
	decrypted_at = Column(TIMESTAMP(timezone=True), nullable=True)
	download_count = Column(Integer, default=0)
	expires_at = Column(TIMESTAMP(timezone=True), nullable=True)
	__table_args__ = (
		Index("idx_encrypted_file_session", "session_id"),
	)

class AuditLog(Base):
	__tablename__ = "audit_log"
	id = Column(Integer, primary_key=True, autoincrement=True)
	session_id = Column(UUID(), ForeignKey("dh_sessions.id"), nullable=True)
	event_type = Column(String(64), nullable=False)
	actor = Column(String(64), nullable=False)  # server, initiator, responder, worker
	event_metadata = Column(JSON, nullable=True)
	timestamp = Column(TIMESTAMP(timezone=True), nullable=False, server_default=sa_text("(datetime('now'))"))
	__table_args__ = (
		Index("idx_audit_session", "session_id"),
		Index("idx_audit_event_type", "event_type"),
	)
