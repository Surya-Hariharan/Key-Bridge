from datetime import datetime
from sqlalchemy import String, Integer, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DHSession(Base):
    __tablename__ = "dh_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_public_key: Mapped[str] = mapped_column(String(4096))
    server_public_key: Mapped[str] = mapped_column(String(4096))
    server_private_key: Mapped[str] = mapped_column(String(4096), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="INITIATED")
    vrh_tag: Mapped[str | None] = mapped_column(String(128), nullable=True)
    s_a_enc_ref: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class OOBToken(Base):
    __tablename__ = "oob_tokens"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    recipient_email: Mapped[str] = mapped_column(String(255), index=True)
    dh_session_id: Mapped[int] = mapped_column(ForeignKey("dh_sessions.id"))
    token: Mapped[str] = mapped_column(String(4096))
    used_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
from sqlalchemy import Column, String, Boolean, Text, TIMESTAMP, ForeignKey, Enum, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base
import enum

Base = declarative_base()

class User(Base):
	__tablename__ = "users"
	id = Column(UUID(as_uuid=True), primary_key=True)
	email = Column(String, unique=True, nullable=True)
	password_hash = Column(String, nullable=False)
	verified = Column(Boolean, default=False)
	created_at = Column(TIMESTAMP(timezone=True))

class SessionStatus(enum.Enum):
	pending = "pending"
	complete = "complete"
	expired = "expired"

class DHSession(Base):
	__tablename__ = "dh_sessions"
	id = Column(UUID(as_uuid=True), primary_key=True)
	initiator_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
	responder_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
	initiator_pub = Column(Text)
	responder_pub = Column(Text)
	vrh_tag = Column(Text)
	s_a_enc_ref = Column(Text)
	created_at = Column(TIMESTAMP(timezone=True))
	expires_at = Column(TIMESTAMP(timezone=True))
	status = Column(String)
	__table_args__ = (
		Index("idx_dh_session_status", "status"),
	)

class OOBToken(Base):
	__tablename__ = "oob_tokens"
	id = Column(UUID(as_uuid=True), primary_key=True)
	dh_session_id = Column(UUID(as_uuid=True), ForeignKey("dh_sessions.id"), nullable=False)
	token_blob = Column(Text, nullable=False)
	recipient_email = Column(String, nullable=False)
	issued_at = Column(TIMESTAMP(timezone=True))
	expiry_at = Column(TIMESTAMP(timezone=True))
	delivered_at = Column(TIMESTAMP(timezone=True))
	used_at = Column(TIMESTAMP(timezone=True))
	revoked = Column(Boolean, default=False)
	signature_kid = Column(String)
	delivered_via = Column(String)
	__table_args__ = (
		Index("idx_oob_recipient", "recipient_email"),
		Index("idx_oob_session", "dh_session_id"),
	)

class EncryptedFile(Base):
	__tablename__ = "encrypted_files"
	id = Column(UUID(as_uuid=True), primary_key=True)
	owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
	file_path = Column(Text)
	aead_nonce = Column(Text)
	aad = Column(Text)
	created_at = Column(TIMESTAMP(timezone=True))
	expires_at = Column(TIMESTAMP(timezone=True))
