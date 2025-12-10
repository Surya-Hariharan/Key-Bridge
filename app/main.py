"""
FastAPI application main module
Professional backend with Argon2id password hashing
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta

from fastapi import FastAPI, HTTPException, Depends, status, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, EmailStr
from uuid import UUID
from typing import Optional, List, Dict, Any
import structlog

from .database import db_manager, init_database, close_database
from .config import settings
from .services.auth_service import (
    AuthService,
    UserExistsError,
    InvalidCredentialsError,
    UserNotFoundError,
    TokenError
)
from .services.session_service import SessionService
from .services.agent_service import AgentService
from .models import SessionStatus, AgentActionType, User
from .tasks.celery_app import celery_app
from sqlalchemy import select

logger = structlog.get_logger(__name__)


# Pydantic schemas
class UserRegister(BaseModel):
    email: EmailStr
    password: str
    first_name: str
    last_name: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class EmailVerification(BaseModel):
    email: EmailStr
    verification_code: str


class PasswordChange(BaseModel):
    current_password: str
    new_password: str


class SessionCreate(BaseModel):
    recipient_email: EmailStr
    document_name: Optional[str] = None
    expires_hours: int = 24


class SessionAccess(BaseModel):
    session_id: UUID
    half_inband: str
    half_oob: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    user_id: str
    email: str
    first_name: str
    last_name: str
    last_login_at: Optional[str] = None


# Security
security = HTTPBearer()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting DH Research Backend")
    
    # Initialize database
    await init_database()
    
    yield
    
    # Shutdown
    logger.info("Shutting down DH Research Backend")
    await close_database()
    await db_manager.close()


# FastAPI app
app = FastAPI(
    title="DH Research Backend",
    description="Enhanced Diffie-Hellman with Automated Signed Out-of-Band Key Delivery + Agentic AI",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Dependencies
from .database import get_db as get_database_session

async def get_db() -> AsyncSession:
    """Get database session."""
    async for session in get_database_session():
        yield session


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
):
    """Get current authenticated user from JWT token."""
    try:
        auth_service = AuthService(db)
        
        # Verify token
        payload = auth_service.verify_token(credentials.credentials, token_type="access")
        user_id = UUID(payload["sub"])
        
        # Get user from database
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return user
        
    except TokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        logger.error("Authentication failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "service": "dh-research-backend"
    }


# Authentication endpoints
@app.post("/auth/register", status_code=status.HTTP_201_CREATED)
async def register_user(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Register a new user with Argon2id password hashing.
    Supports passwords of ANY length.
    """
    try:
        auth_service = AuthService(db)
        user = await auth_service.register_user(
            email=user_data.email,
            password=user_data.password,
            first_name=user_data.first_name,
            last_name=user_data.last_name
        )
        
        return {
            "user_id": str(user.id),
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "message": "Registration successful. Please check your email for verification code."
        }
        
    except UserExistsError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Registration failed", error=str(e))
        raise HTTPException(status_code=500, detail="Registration failed. Please try again later.")


@app.post("/auth/verify-email")
async def verify_email(
    verification_data: EmailVerification,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """Verify user email with verification code."""
    try:
        auth_service = AuthService(db)
        user = await auth_service.verify_email(
            email=verification_data.email,
            verification_code=verification_data.verification_code
        )
        
        return {
            "message": "Email verified successfully",
            "email": user.email,
            "verified": True
        }
        
    except (InvalidCredentialsError, UserNotFoundError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Email verification failed", error=str(e))
        raise HTTPException(status_code=500, detail="Verification failed")


@app.post("/auth/login", response_model=TokenResponse)
async def login_user(
    login_data: UserLogin,
    db: AsyncSession = Depends(get_db)
) -> TokenResponse:
    """
    Authenticate user and return JWT tokens.
    Supports passwords of ANY length with Argon2id.
    """
    try:
        auth_service = AuthService(db)
        
        # Authenticate user
        user, needs_rehash = await auth_service.authenticate_user(
            email=login_data.email,
            password=login_data.password
        )
        
        # Generate tokens
        access_token = auth_service.create_access_token(user)
        refresh_token = auth_service.create_refresh_token(user)
        
        # Update last login
        user.last_login_at = datetime.now(timezone.utc)
        await db.commit()
        
        logger.info("User logged in successfully", user_id=str(user.id))
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer"
        )
        
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )
    except Exception as e:
        logger.error("Login failed", error=str(e))
        raise HTTPException(status_code=500, detail="Login failed")


@app.post("/auth/refresh", response_model=Dict[str, str])
async def refresh_token(
    refresh_data: Dict[str, str],
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """Generate new access token from refresh token."""
    try:
        auth_service = AuthService(db)
        new_access_token = await auth_service.refresh_access_token(
            refresh_data.get("refresh_token")
        )
        
        return {
            "access_token": new_access_token,
            "token_type": "bearer"
        }
        
    except TokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    except Exception as e:
        logger.error("Token refresh failed", error=str(e))
        raise HTTPException(status_code=500, detail="Token refresh failed")


@app.get("/auth/me", response_model=UserResponse)
async def get_current_user_info(current_user=Depends(get_current_user)) -> UserResponse:
    """Get current authenticated user information."""
    return UserResponse(
        user_id=str(current_user.id),
        email=current_user.email,
        first_name=current_user.first_name,
        last_name=current_user.last_name,
        last_login_at=current_user.last_login_at.isoformat() if current_user.last_login_at else None
    )


@app.post("/auth/change-password")
async def change_password(
    password_data: PasswordChange,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """Change user password with current password verification."""
    try:
        auth_service = AuthService(db)
        await auth_service.change_password(
            user_id=current_user.id,
            current_password=password_data.current_password,
            new_password=password_data.new_password
        )
        
        return {"message": "Password changed successfully"}
        
    except InvalidCredentialsError:
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Password change failed", error=str(e))
        raise HTTPException(status_code=500, detail="Password change failed")


@app.post("/auth/resend-verification")
async def resend_verification(
    email_data: Dict[str, str],
    db: AsyncSession = Depends(get_db)
):
    """Resend email verification code."""
    try:
        auth_service = AuthService(db)
        success = await auth_service.resend_verification_code(email_data.get("email"))
        
        if not success:
            raise HTTPException(status_code=400, detail="Failed to resend verification")
        
        return {"message": "Verification code sent"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Resend verification failed", error=str(e))
        raise HTTPException(status_code=500, detail="Resend verification failed")


# Session management endpoints
@app.post("/sessions", response_model=Dict[str, Any])
async def create_session(
    session_data: SessionCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new DH key exchange session."""
    try:
        session_service = SessionService(db)
        result = await session_service.create_session(
            user_id=current_user.id,
            recipient_email=session_data.recipient_email,
            document_name=session_data.document_name,
            expires_hours=session_data.expires_hours
        )
        return result
    except Exception as e:
        logger.error("Session creation failed", error=str(e))
        raise HTTPException(status_code=500, detail="Session creation failed")


@app.post("/sessions/upload", response_model=Dict[str, Any])
async def create_session_with_file(
    recipient_email: str,
    document_name: Optional[str] = None,
    expires_hours: int = 24,
    file: UploadFile = File(...),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a session with file upload."""
    try:
        # Save uploaded file temporarily
        import tempfile
        import os
        
        with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            temp_path = tmp_file.name
        
        try:
            session_service = SessionService(db)
            result = await session_service.create_session(
                user_id=current_user.id,
                recipient_email=recipient_email,
                document_path=temp_path,
                document_name=document_name or file.filename,
                expires_hours=expires_hours
            )
            return result
        finally:
            # Clean up temp file
            os.unlink(temp_path)
            
    except Exception as e:
        logger.error("Session creation with file failed", error=str(e))
        raise HTTPException(status_code=500, detail="Session creation failed")


@app.post("/sessions/access", response_model=Dict[str, Any])
async def verify_session_access(
    access_data: SessionAccess,
    db: AsyncSession = Depends(get_db)
):
    """Verify access to session using key halves."""
    try:
        session_service = SessionService(db)
        result = await session_service.verify_access(
            session_id=access_data.session_id,
            half_inband=access_data.half_inband,
            half_oob=access_data.half_oob
        )
        
        if not result.get("access_granted"):
            raise HTTPException(
                status_code=401,
                detail=result.get("error", "Access denied")
            )
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Session access verification failed", error=str(e))
        raise HTTPException(status_code=500, detail="Access verification failed")


@app.post("/sessions/download")
async def download_session_file(
    access_data: SessionAccess,
    db: AsyncSession = Depends(get_db)
):
    """Download encrypted file using key halves."""
    try:
        session_service = SessionService(db)
        file_data = await session_service.download_file(
            session_id=access_data.session_id,
            half_inband=access_data.half_inband,
            half_oob=access_data.half_oob
        )
        
        if file_data is None:
            raise HTTPException(status_code=404, detail="File not found or access denied")
        
        # Return file data as response
        from fastapi.responses import Response
        return Response(
            content=file_data,
            media_type="application/octet-stream",
            headers={"Content-Disposition": "attachment; filename=decrypted_file"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("File download failed", error=str(e))
        raise HTTPException(status_code=500, detail="File download failed")


@app.get("/sessions", response_model=List[Dict[str, Any]])
async def get_user_sessions(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all sessions for the current user."""
    try:
        session_service = SessionService(db)
        sessions = await session_service.get_user_sessions(current_user.id)
        return sessions
    except Exception as e:
        logger.error("Failed to get user sessions", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get sessions")


@app.post("/sessions/{session_id}/rekey")
async def rekey_session(
    session_id: UUID,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually rekey a session."""
    try:
        session_service = SessionService(db)
        result = await session_service.rekey_session(session_id)
        return result
    except Exception as e:
        logger.error("Session rekeying failed", error=str(e))
        raise HTTPException(status_code=500, detail="Session rekeying failed")


@app.post("/sessions/{session_id}/suspend")
async def suspend_session(
    session_id: UUID,
    reason_data: Dict[str, str],
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Suspend a session."""
    try:
        session_service = SessionService(db)
        success = await session_service.suspend_session(
            session_id=session_id,
            reason=reason_data.get("reason", "Manual suspension")
        )
        
        if not success:
            raise HTTPException(status_code=400, detail="Failed to suspend session")
        
        return {"message": "Session suspended successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Session suspension failed", error=str(e))
        raise HTTPException(status_code=500, detail="Session suspension failed")


# Agent endpoints
@app.get("/agent/assessments", response_model=List[Dict[str, Any]])
async def get_risk_assessments(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get risk assessments for sessions."""
    try:
        agent_service = AgentService(db)
        assessments = await agent_service.monitor_sessions()
        return assessments
    except Exception as e:
        logger.error("Failed to get risk assessments", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get assessments")


@app.post("/agent/assess/{session_id}", response_model=Dict[str, Any])
async def assess_session_risk(
    session_id: UUID,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get risk assessment for a specific session."""
    try:
        agent_service = AgentService(db)
        assessment = await agent_service.assess_risk(session_id)
        return assessment
    except Exception as e:
        logger.error("Risk assessment failed", error=str(e))
        raise HTTPException(status_code=500, detail="Risk assessment failed")


@app.post("/agent/action")
async def trigger_agent_action(
    action_data: Dict[str, Any],
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Trigger an agent action manually."""
    try:
        agent_service = AgentService(db)
        
        action_id = await agent_service.trigger_action(
            session_id=UUID(action_data["session_id"]),
            action_type=AgentActionType(action_data["action_type"]),
            risk_score=action_data.get("risk_score", 0.5),
            rationale=action_data.get("rationale", "Manual trigger")
        )
        
        return {"action_id": str(action_id)}
    except Exception as e:
        logger.error("Agent action trigger failed", error=str(e))
        raise HTTPException(status_code=500, detail="Action trigger failed")


@app.get("/agent/actions", response_model=List[Dict[str, Any]])
async def get_agent_actions(
    session_id: Optional[UUID] = None,
    limit: int = 50,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get agent actions history."""
    try:
        agent_service = AgentService(db)
        actions = await agent_service.get_agent_actions(
            session_id=session_id,
            limit=limit
        )
        return actions
    except Exception as e:
        logger.error("Failed to get agent actions", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get actions")


# Admin/monitoring endpoints
@app.get("/admin/stats", response_model=Dict[str, Any])
async def get_system_stats(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get system statistics."""
    try:
        from sqlalchemy import func, select
        from .models import Session, User, AgentAction
        
        # Count active sessions
        active_sessions_stmt = select(func.count(Session.id)).where(
            Session.status == SessionStatus.ACTIVE
        )
        active_sessions_result = await db.execute(active_sessions_stmt)
        active_sessions = active_sessions_result.scalar()
        
        # Count total users
        total_users_stmt = select(func.count(User.id))
        total_users_result = await db.execute(total_users_stmt)
        total_users = total_users_result.scalar()
        
        # Count recent agent actions
        recent_actions_stmt = select(func.count(AgentAction.id)).where(
            AgentAction.triggered_at >= datetime.now(timezone.utc) - timedelta(hours=24)
        )
        recent_actions_result = await db.execute(recent_actions_stmt)
        recent_actions = recent_actions_result.scalar()
        
        return {
            "active_sessions": active_sessions,
            "total_users": total_users,
            "recent_agent_actions": recent_actions,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    except Exception as e:
        logger.error("Failed to get system stats", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get stats")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )