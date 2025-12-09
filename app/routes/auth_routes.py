from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone, timedelta
import uuid

from ..dependencies.database import get_db
from ..schemas.auth_schema import RegisterRequest, RegisterResponse, LoginRequest, LoginResponse
from ..storage.models import User
from ..security.hashing_tools import hash_password, verify_password
from ..services.token_service import create_access_token
from ..utils.audit import append_audit

router = APIRouter()


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db: Session = Depends(get_db)):
    """
    Register a new user account
    
    - Validates email uniqueness
    - Hashes password with bcrypt
    - Creates user record in PostgreSQL
    - Returns user_id for subsequent operations
    """
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == request.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password
    password_hash = hash_password(request.password)
    
    # Create new user
    user_id = uuid.uuid4()
    new_user = User(
        id=user_id,
        email=request.email,
        password_hash=password_hash,
        verified=False,
        created_at=datetime.now(timezone.utc)
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Log audit event
    append_audit(
        db=db,
        event_type="user_registered",
        actor="system",
        metadata={"user_id": str(user_id), "email": request.email}
    )
    
    return RegisterResponse(
        user_id=str(user_id),
        email=request.email,
        message="Registration successful. Please verify your email."
    )


@router.post("/login", response_model=LoginResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """
    Authenticate user and issue JWT access token
    
    - Validates credentials against PostgreSQL
    - Issues JWT with 24-hour expiry
    - Returns access token for authenticated requests
    """
    # Find user by email
    user = db.query(User).filter(User.email == request.email).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Verify password
    if not verify_password(request.password, user.password_hash):
        # Log failed login attempt
        append_audit(
            db=db,
            event_type="login_failed",
            actor="user",
            metadata={"email": request.email, "reason": "invalid_password"}
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Generate JWT token
    access_token = create_access_token(
        data={"sub": str(user.id), "email": user.email},
        expires_delta=timedelta(hours=24)
    )
    
    # Log successful login
    append_audit(
        db=db,
        event_type="user_logged_in",
        actor="user",
        metadata={"user_id": str(user.id), "email": user.email}
    )
    
    return LoginResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=str(user.id),
        email=user.email
    )

