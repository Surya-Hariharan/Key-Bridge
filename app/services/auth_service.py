"""
Professional Authentication Service
Clean architecture with comprehensive error handling
"""
import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import jwt, JWTError
import structlog

from ..models import User
from ..config import settings
from ..security.password_hasher import hash_password, verify_password, needs_rehash
from ..services.email_service import EmailService

logger = structlog.get_logger(__name__)


class AuthenticationError(Exception):
    """Base exception for authentication errors"""
    pass


class UserExistsError(AuthenticationError):
    """User already exists"""
    pass


class InvalidCredentialsError(AuthenticationError):
    """Invalid email or password"""
    pass


class UserNotFoundError(AuthenticationError):
    """User not found"""
    pass


class TokenError(AuthenticationError):
    """Token generation or validation error"""
    pass


class AuthService:
    """
    Professional authentication service with:
    - Argon2id password hashing (unlimited password length)
    - JWT token management
    - Email verification
    - Secure password change
    - Comprehensive audit logging
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.email_service = EmailService()
    
    async def register_user(
        self,
        email: str,
        password: str,
        first_name: str,
        last_name: str,
        phone: Optional[str] = None
    ) -> User:
        """
        Register a new user with email verification.
        
        Args:
            email: User email (must be unique)
            password: Plain password (any length supported)
            first_name: User's first name
            last_name: User's last name
            phone: Optional phone number
            
        Returns:
            Created User object
            
        Raises:
            UserExistsError: If email already registered
            ValueError: If required fields are invalid
        """
        # Validate inputs
        if not email or not password or not first_name or not last_name:
            raise ValueError("Email, password, first_name, and last_name are required")
        
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters")
        
        # Check if user exists
        existing_user = await self._get_user_by_email(email)
        if existing_user:
            logger.warning("Registration attempt with existing email", email=email)
            raise UserExistsError(f"User with email {email} already exists")
        
        try:
            # Hash password with Argon2id
            password_hash = hash_password(password)
            
            # Generate verification code
            verification_code = self._generate_verification_code()
            verification_expires = datetime.now(timezone.utc) + timedelta(hours=24)
            
            # Create user
            new_user = User(
                email=email,
                password_hash=password_hash,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                is_verified=False,
                verification_code=verification_code,
                verification_expires_at=verification_expires,
                email_verified=False
            )
            
            self.db.add(new_user)
            await self.db.commit()
            await self.db.refresh(new_user)
            
            # Send verification email (async, don't wait)
            try:
                await self.email_service.send_verification_email(
                    email=email,
                    verification_code=verification_code,
                    user_name=f"{first_name} {last_name}"
                )
            except Exception as e:
                logger.error("Failed to send verification email", error=str(e), email=email)
                # Don't fail registration if email fails
            
            logger.info("User registered successfully", user_id=str(new_user.id), email=email)
            return new_user
            
        except Exception as e:
            await self.db.rollback()
            logger.error("User registration failed", error=str(e), email=email)
            raise RuntimeError(f"Failed to register user: {str(e)}")
    
    async def authenticate_user(self, email: str, password: str) -> Tuple[User, bool]:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email
            password: Plain password
            
        Returns:
            Tuple of (User object, needs_password_rehash)
            
        Raises:
            InvalidCredentialsError: If credentials are invalid
        """
        # Get user
        user = await self._get_user_by_email(email)
        if not user:
            logger.warning("Login attempt with non-existent email", email=email)
            raise InvalidCredentialsError("Invalid email or password")
        
        # Verify password
        if not verify_password(password, user.password_hash):
            logger.warning("Login attempt with incorrect password", user_id=str(user.id))
            raise InvalidCredentialsError("Invalid email or password")
        
        # Check if password needs rehashing
        should_rehash = needs_rehash(user.password_hash)
        
        logger.info("User authenticated successfully", user_id=str(user.id), email=email)
        return user, should_rehash
    
    async def change_password(
        self,
        user_id: UUID,
        current_password: str,
        new_password: str
    ) -> None:
        """
        Change user password with current password verification.
        
        Args:
            user_id: User UUID
            current_password: Current password for verification
            new_password: New password to set
            
        Raises:
            UserNotFoundError: If user doesn't exist
            InvalidCredentialsError: If current password is wrong
            ValueError: If new password is invalid
        """
        if len(new_password) < 8:
            raise ValueError("New password must be at least 8 characters")
        
        # Get user
        user = await self._get_user_by_id(user_id)
        if not user:
            raise UserNotFoundError(f"User {user_id} not found")
        
        # Verify current password
        if not verify_password(current_password, user.password_hash):
            logger.warning("Password change failed: incorrect current password", user_id=str(user_id))
            raise InvalidCredentialsError("Current password is incorrect")
        
        # Hash new password
        new_hash = hash_password(new_password)
        
        # Update password
        user.password_hash = new_hash
        await self.db.commit()
        
        logger.info("Password changed successfully", user_id=str(user_id))
    
    async def verify_email(self, email: str, code: str) -> User:
        """
        Verify user email with verification code.
        
        Args:
            email: User email
            code: 6-digit verification code
            
        Returns:
            Verified User object
            
        Raises:
            InvalidCredentialsError: If code is invalid or expired
        """
        user = await self._get_user_by_email(email)
        if not user:
            raise UserNotFoundError(f"User with email {email} not found")
        
        if user.is_verified:
            logger.info("Email already verified", user_id=str(user.id))
            return user
        
        # Check code and expiry
        if not user.verification_code or user.verification_code != code:
            logger.warning("Invalid verification code", user_id=str(user.id))
            raise InvalidCredentialsError("Invalid verification code")
        
        if user.verification_expires_at and user.verification_expires_at < datetime.now(timezone.utc):
            logger.warning("Verification code expired", user_id=str(user.id))
            raise InvalidCredentialsError("Verification code has expired")
        
        # Mark as verified
        user.is_verified = True
        user.email_verified = True
        user.verification_code = None
        user.verification_expires_at = None
        await self.db.commit()
        
        logger.info("Email verified successfully", user_id=str(user.id))
        return user
    
    def create_access_token(self, user: User, expires_delta: Optional[timedelta] = None) -> str:
        """
        Create JWT access token for user.
        
        Args:
            user: User object
            expires_delta: Optional custom expiration time
            
        Returns:
            JWT token string
        """
        if expires_delta is None:
            expires_delta = timedelta(hours=settings.access_token_expire_hours)
        
        expire = datetime.now(timezone.utc) + expires_delta
        
        payload = {
            "sub": str(user.id),
            "email": user.email,
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": "access"
        }
        
        try:
            token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
            return token
        except Exception as e:
            logger.error("Failed to create access token", error=str(e))
            raise TokenError(f"Failed to create access token: {str(e)}")
    
    def create_refresh_token(self, user: User) -> str:
        """
        Create JWT refresh token for user.
        
        Args:
            user: User object
            
        Returns:
            JWT refresh token string
        """
        expires_delta = timedelta(days=settings.refresh_token_expire_days)
        expire = datetime.now(timezone.utc) + expires_delta
        
        payload = {
            "sub": str(user.id),
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": "refresh"
        }
        
        try:
            token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
            return token
        except Exception as e:
            logger.error("Failed to create refresh token", error=str(e))
            raise TokenError(f"Failed to create refresh token: {str(e)}")
    
    def verify_token(self, token: str, token_type: str = "access") -> dict:
        """
        Verify and decode JWT token.
        
        Args:
            token: JWT token string
            token_type: Expected token type ("access" or "refresh")
            
        Returns:
            Decoded token payload
            
        Raises:
            TokenError: If token is invalid or expired
        """
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            
            # Verify token type
            if payload.get("type") != token_type:
                raise TokenError(f"Invalid token type. Expected {token_type}")
            
            return payload
            
        except JWTError as e:
            logger.warning("Token verification failed", error=str(e))
            raise TokenError(f"Invalid or expired token: {str(e)}")
    
    async def refresh_access_token(self, refresh_token: str) -> str:
        """
        Generate new access token from refresh token.
        
        Args:
            refresh_token: Valid refresh token
            
        Returns:
            New access token
            
        Raises:
            TokenError: If refresh token is invalid
            UserNotFoundError: If user no longer exists
        """
        # Verify refresh token
        payload = self.verify_token(refresh_token, token_type="refresh")
        
        user_id = UUID(payload["sub"])
        user = await self._get_user_by_id(user_id)
        
        if not user:
            raise UserNotFoundError(f"User {user_id} not found")
        
        # Create new access token
        return self.create_access_token(user)
    
    # Private helper methods
    
    async def _get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email"""
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()
    
    async def _get_user_by_id(self, user_id: UUID) -> Optional[User]:
        """Get user by ID"""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        return result.scalar_one_or_none()
    
    def _generate_verification_code(self) -> str:
        """Generate 6-digit verification code"""
        return f"{secrets.randbelow(1000000):06d}"
