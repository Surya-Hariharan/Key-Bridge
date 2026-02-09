"""
Database Models

SQLAlchemy models for database tables.
"""

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float
from sqlalchemy.sql import func
from datetime import datetime

from app.database import Base


class User(Base):
    """User model for authentication and authorization."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    full_name = Column(String(100))
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    role = Column(String(20), default="operator")  # admin, operator, viewer
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True))
    
    def __repr__(self):
        return f"<User {self.username}>"


class SessionLog(Base):
    """Session monitoring logs for audit trail."""
    
    __tablename__ = "session_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), index=True, nullable=False)
    peer_fingerprint = Column(String(255))
    verdict = Column(String(20))  # OK, SUSPICIOUS, COMPROMISED
    confidence_score = Column(Float)
    rtt_count = Column(Integer, default=0)
    avg_rtt = Column(Float)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<SessionLog {self.session_id}>"


class AuditLog(Base):
    """Audit log for tracking user actions."""
    
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    username = Column(String(50))
    action = Column(String(100))  # login, logout, create_session, etc.
    resource = Column(String(100))  # sessions, users, etc.
    resource_id = Column(String(100))
    ip_address = Column(String(50))
    user_agent = Column(String(255))
    status = Column(String(20))  # success, failure
    details = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<AuditLog {self.action} by {self.username}>"
