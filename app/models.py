"""
Enhanced Database Models for DH Key Exchange with Agentic AI
"""

import uuid
from datetime import datetime, timezone
from enum import Enum as PyEnum
from typing import Optional, Dict, Any

from sqlalchemy import (
    Column, String, Text, Boolean, DateTime, Float, Integer,
    ForeignKey, UUID, LargeBinary, JSON, Enum
)
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, relationship, Mapped, mapped_column
from sqlalchemy.sql import func


class Base(AsyncAttrs, DeclarativeBase):
    """Base model with common fields and async support"""
    pass


class SessionStatus(PyEnum):
    """Session status enumeration"""
    WAITING_FOR_OOB = "waiting_for_oob"
    READY = "ready" 
    COMPLETED = "completed"
    EXPIRED = "expired"
    SUSPENDED = "suspended"
    REKEYED = "rekeyed"


class ShareType(PyEnum):
    """Key share type enumeration"""
    INBAND = "inband"
    OOB = "oob"


class ShareStatus(PyEnum):
    """Share delivery status"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"


class AgentActionType(PyEnum):
    """Agent action type enumeration"""
    SUSPEND_SESSION = "suspend_session"
    REKEY_SESSION = "rekey_session" 
    NOTIFY_OWNER = "notify_owner"
    BLOCK_ACCESS = "block_access"


class ActionStatus(PyEnum):
    """Action status enumeration"""
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class User(Base):
    """User model with authentication and profile data"""
    __tablename__ = "users"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    verification_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    verification_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    
    # Relationships
    owned_sessions: Mapped[list["Session"]] = relationship(
        "Session", back_populates="owner", cascade="all, delete-orphan"
    )
    audit_logs: Mapped[list["AuditLog"]] = relationship(
        "AuditLog", back_populates="user", cascade="all, delete-orphan"
    )


class Session(Base):
    """Session model for DH key exchange sessions"""
    __tablename__ = "sessions"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True
    )
    recipient_email: Mapped[str] = mapped_column(String(255), nullable=False)
    document_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[SessionStatus] = mapped_column(
        Enum(SessionStatus), nullable=False, default=SessionStatus.WAITING_FOR_OOB
    )
    
    # DH parameters and encryption keys (JSON for flexibility)
    dh_params: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    
    # Encrypted AES key (encrypted with server master key)
    aes_key_enc: Mapped[Optional[bytes]] = mapped_column(LargeBinary, nullable=True)
    
    # Hashed halves for verification (bcrypt or HMAC)
    half_inband_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    half_oob_hash: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Session timing and expiry
    expiry_ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )
    
    # Risk scoring for agent
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Relationships
    owner: Mapped[User] = relationship("User", back_populates="owned_sessions")
    key_shares: Mapped[list["KeyShare"]] = relationship(
        "KeyShare", back_populates="session", cascade="all, delete-orphan"
    )
    agent_actions: Mapped[list["AgentAction"]] = relationship(
        "AgentAction", back_populates="session", cascade="all, delete-orphan"
    )


class KeyShare(Base):
    """Key share delivery tracking"""
    __tablename__ = "key_shares"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True
    )
    share_type: Mapped[ShareType] = mapped_column(Enum(ShareType), nullable=False)
    sent_to: Mapped[str] = mapped_column(String(255), nullable=False)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[ShareStatus] = mapped_column(
        Enum(ShareStatus), nullable=False, default=ShareStatus.PENDING
    )
    
    # Delivery metadata (retry count, error messages, etc.)
    delivery_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    
    # Relationships
    session: Mapped[Session] = relationship("Session", back_populates="key_shares")


class AgentAction(Base):
    """Agent-triggered actions and decisions"""
    __tablename__ = "agent_actions"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=True, index=True
    )
    action_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    payload: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    
    # Relationships
    session: Mapped[Optional[Session]] = relationship("Session", back_populates="agent_actions")


class AuditLog(Base):
    """Comprehensive audit logging"""
    __tablename__ = "audit_logs"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    event_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(45), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    
    # Relationships
    user: Mapped[Optional[User]] = relationship("User", back_populates="audit_logs")


# Encrypted file storage model for session files
class EncryptedFile(Base):
    """Encrypted file storage"""
    __tablename__ = "encrypted_files"
    
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sessions.id"), nullable=False, index=True
    )
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)  # SHA256
    
    # Storage path (relative to data directory)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Encryption metadata
    nonce: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    tag: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )
    downloaded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    download_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)