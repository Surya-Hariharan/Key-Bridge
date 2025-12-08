from datetime import datetime
import enum
from sqlalchemy import Column, String, Boolean, Text, TIMESTAMP, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class User(Base):
	__tablename__ = "users"
	id = Column(UUID(as_uuid=True), primary_key=True)
	email = Column(String(255), unique=True, nullable=False)
	password_hash = Column(String(255), nullable=False)
	verified = Column(Boolean, default=False)
	created_at = Column(TIMESTAMP(timezone=True), nullable=False)

class SessionStatus(enum.Enum):
	pending = "pending"
	complete = "complete"
	expired = "expired"

class DHSession(Base):
	__tablename__ = "dh_sessions"
	id = Column(UUID(as_uuid=True), primary_key=True)
	initiator_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
	responder_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
	initiator_pub = Column(Text, nullable=True)
	responder_pub = Column(Text, nullable=True)
	vrh_tag = Column(Text, nullable=True)
	s_a_enc_ref = Column(Text, nullable=True)
	created_at = Column(TIMESTAMP(timezone=True), nullable=False)
	expires_at = Column(TIMESTAMP(timezone=True), nullable=False)
	status = Column(String(16), nullable=False)
	__table_args__ = (
		Index("idx_dh_session_status", "status"),
	)

class OOBToken(Base):
	__tablename__ = "oob_tokens"
	id = Column(UUID(as_uuid=True), primary_key=True)
	dh_session_id = Column(UUID(as_uuid=True), ForeignKey("dh_sessions.id"), nullable=False)
	token_blob = Column(Text, nullable=False)
	envelope_key = Column(Text, nullable=False)
	recipient_email = Column(String(255), nullable=False)
	issued_at = Column(TIMESTAMP(timezone=True), nullable=False)
	expiry_at = Column(TIMESTAMP(timezone=True), nullable=False)
	delivered_at = Column(TIMESTAMP(timezone=True), nullable=True)
	used_at = Column(TIMESTAMP(timezone=True), nullable=True)
	revoked = Column(Boolean, default=False)
	signature_kid = Column(String(64), nullable=False)
	delivered_via = Column(String(32), nullable=True)
	__table_args__ = (
		Index("idx_oob_recipient", "recipient_email"),
		Index("idx_oob_session", "dh_session_id"),
	)

class EncryptedFile(Base):
	__tablename__ = "encrypted_files"
	id = Column(UUID(as_uuid=True), primary_key=True)
	owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
	file_path = Column(Text, nullable=False)
	aead_nonce = Column(Text, nullable=False)
	aad = Column(Text, nullable=False)
	created_at = Column(TIMESTAMP(timezone=True), nullable=False)
	expires_at = Column(TIMESTAMP(timezone=True), nullable=True)
