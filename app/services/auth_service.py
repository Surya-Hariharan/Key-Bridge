"""
Authentication service with JWT and user management
"""

import secrets
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from passlib.context import CryptContext
from jose import jwt, JWTError
import structlog

from ..models import User
from ..config import settings
from ..services.email_service import EmailService

logger = structlog.get_logger(__name__)


class AuthService:
    """
    Service for user authentication, registration, and JWT management.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.email_service = EmailService()
    
    def _hash_password(self, password: str) -> str:
        """Hash password using bcrypt. Truncate to 72 bytes due to bcrypt limitation."""
        # bcrypt has a 72-byte limit, so truncate password if needed
        if len(password) > 72:
            password = password[:72]
        return self.pwd_context.hash(password)
    
    def _verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash."""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def _generate_verification_code(self) -> str:
        """Generate 6-digit verification code."""
        return f"{secrets.randbelow(1000000):06d}"
    
    async def register_user(self, 
                           email: str, 
                           password: str, 
                           first_name: str, 
                           last_name: str) -> Dict[str, Any]:
        """
        Register a new user.
        
        Args:
            email: User email
            password: Plain text password
            first_name: First name
            last_name: Last name
            
        Returns:
            Dict containing user info and verification details
        """
        
        try:
            # Check if user exists
            stmt = select(User).where(User.email == email.lower())
            result = await self.db.execute(stmt)
            existing_user = result.scalar_one_or_none()
            
            if existing_user:
                raise ValueError("User already exists with this email")
            
            # Generate verification code
            verification_code = self._generate_verification_code()
            verification_expires = datetime.now(timezone.utc) + timedelta(hours=24)
            
            # Create user
            user = User(
                id=uuid4(),
                email=email.lower(),
                password_hash=self._hash_password(password),
                first_name=first_name,
                last_name=last_name,
                is_verified=False,
                verification_code=verification_code,
                verification_expires_at=verification_expires
            )
            
            self.db.add(user)
            await self.db.commit()
            
            # Send verification email
            try:
                await self.email_service.send_verification_email(
                    recipient_email=email,
                    user_name=f"{first_name} {last_name}",
                    verification_code=verification_code
                )
                verification_sent = True
            except Exception as e:
                logger.error("Failed to send verification email", 
                           user_id=str(user.id), 
                           error=str(e))
                verification_sent = False
            
            logger.info("User registered successfully", 
                       user_id=str(user.id), 
                       email=email)
            
            return {
                "user_id": str(user.id),
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "verification_sent": verification_sent,
                "requires_verification": True
            }
            
        except Exception as e:
            await self.db.rollback()
            logger.error("Failed to register user", 
                        email=email, 
                        error=str(e))
            raise
    
    async def verify_email(self, email: str, verification_code: str) -> Dict[str, Any]:
        """
        Verify user email with code.
        
        Args:
            email: User email
            verification_code: 6-digit verification code
            
        Returns:
            Dict containing verification result
        """
        
        try:
            # Get user
            stmt = select(User).where(User.email == email.lower())
            result = await self.db.execute(stmt)
            user = result.scalar_one_or_none()
            
            if not user:
                return {
                    "verified": False,
                    "error": "User not found"
                }
            
            if user.is_verified:
                return {
                    "verified": True,
                    "message": "Email already verified"
                }
            
            # Check verification code and expiry
            if (user.verification_code != verification_code or 
                user.verification_expires_at < datetime.now(timezone.utc)):
                return {
                    "verified": False,
                    "error": "Invalid or expired verification code"
                }
            
            # Mark as verified
            user.is_verified = True
            user.verified_at = datetime.now(timezone.utc)
            user.verification_code = None
            user.verification_expires_at = None
            
            await self.db.commit()
            
            logger.info("Email verified successfully", user_id=str(user.id))
            
            return {
                "verified": True,
                "user_id": str(user.id),
                "email": user.email
            }
            
        except Exception as e:
            await self.db.rollback()
            logger.error("Failed to verify email", 
                        email=email, 
                        error=str(e))
            raise
    
    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """
        Authenticate user with email and password.
        
        Args:
            email: User email
            password: Plain text password
            
        Returns:
            User object if authenticated, None otherwise
        """
        
        try:
            stmt = select(User).where(User.email == email.lower())
            result = await self.db.execute(stmt)
            user = result.scalar_one_or_none()
            
            if not user:
                logger.warning("Authentication failed - user not found", email=email)
                return None
            
            if not self._verify_password(password, user.password_hash):
                logger.warning("Authentication failed - invalid password", 
                             user_id=str(user.id))
                return None
            
            if not user.is_verified:
                logger.warning("Authentication failed - email not verified", 
                             user_id=str(user.id))
                return None
            
            # Update last login
            user.last_login_at = datetime.now(timezone.utc)
            await self.db.commit()
            
            logger.info("User authenticated successfully", user_id=str(user.id))
            return user
            
        except Exception as e:
            logger.error("Authentication error", email=email, error=str(e))
            return None
    
    def create_access_token(self, user_id: UUID, expires_delta: Optional[timedelta] = None) -> str:
        """
        Create JWT access token.
        
        Args:
            user_id: User UUID
            expires_delta: Token expiry duration
            
        Returns:
            JWT token string
        """
        
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(hours=settings.access_token_expire_hours)
        
        to_encode = {
            "sub": str(user_id),
            "exp": expire,
            "type": "access"
        }
        
        return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    
    def create_refresh_token(self, user_id: UUID) -> str:
        """
        Create JWT refresh token.
        
        Args:
            user_id: User UUID
            
        Returns:
            JWT refresh token string
        """
        
        expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
        
        to_encode = {
            "sub": str(user_id),
            "exp": expire,
            "type": "refresh"
        }
        
        return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    
    async def verify_token(self, token: str) -> Optional[User]:
        """
        Verify JWT token and return user.
        
        Args:
            token: JWT token string
            
        Returns:
            User object if valid, None otherwise
        """
        
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            user_id = payload.get("sub")
            token_type = payload.get("type", "access")
            
            if user_id is None or token_type != "access":
                return None
            
            # Get user from database
            stmt = select(User).where(User.id == UUID(user_id))
            result = await self.db.execute(stmt)
            user = result.scalar_one_or_none()
            
            if user is None:
                logger.warning("Token validation failed - user not found", user_id=user_id)
                return None
            
            if not user.is_verified:
                logger.warning("Token validation failed - user not verified", user_id=user_id)
                return None
            
            return user
            
        except JWTError as e:
            logger.warning("Token validation failed", error=str(e))
            return None
        except Exception as e:
            logger.error("Token verification error", error=str(e))
            return None
    
    async def refresh_access_token(self, refresh_token: str) -> Optional[Dict[str, str]]:
        """
        Create new access token from refresh token.
        
        Args:
            refresh_token: JWT refresh token
            
        Returns:
            Dict with new tokens or None if invalid
        """
        
        try:
            payload = jwt.decode(refresh_token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            user_id = payload.get("sub")
            token_type = payload.get("type")
            
            if user_id is None or token_type != "refresh":
                return None
            
            # Verify user exists and is verified
            stmt = select(User).where(User.id == UUID(user_id))
            result = await self.db.execute(stmt)
            user = result.scalar_one_or_none()
            
            if user is None or not user.is_verified:
                return None
            
            # Create new tokens
            new_access_token = self.create_access_token(user.id)
            new_refresh_token = self.create_refresh_token(user.id)
            
            return {
                "access_token": new_access_token,
                "refresh_token": new_refresh_token,
                "token_type": "bearer"
            }
            
        except JWTError:
            return None
        except Exception as e:
            logger.error("Token refresh error", error=str(e))
            return None
    
    async def login_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Complete login flow with token generation.
        
        Args:
            email: User email
            password: User password
            
        Returns:
            Dict containing tokens and user info
        """
        
        user = await self.authenticate_user(email, password)
        
        if not user:
            return None
        
        access_token = self.create_access_token(user.id)
        refresh_token = self.create_refresh_token(user.id)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {
                "user_id": str(user.id),
                "email": user.email,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "last_login_at": user.last_login_at.isoformat()
            }
        }
    
    async def change_password(self, user_id: UUID, current_password: str, new_password: str) -> bool:
        """
        Change user password.
        
        Args:
            user_id: User UUID
            current_password: Current password
            new_password: New password
            
        Returns:
            True if successful
        """
        
        try:
            # Get user
            stmt = select(User).where(User.id == user_id)
            result = await self.db.execute(stmt)
            user = result.scalar_one_or_none()
            
            if not user:
                return False
            
            # Verify current password
            if not self._verify_password(current_password, user.password_hash):
                return False
            
            # Update password
            user.password_hash = self._hash_password(new_password)
            user.password_changed_at = datetime.now(timezone.utc)
            
            await self.db.commit()
            
            # Send notification email
            try:
                await self.email_service.send_security_notification(
                    recipient_email=user.email,
                    user_name=f"{user.first_name} {user.last_name}",
                    message="Your password has been successfully changed.",
                    notification_type="password_changed"
                )
            except Exception as e:
                logger.warning("Failed to send password change notification", 
                             user_id=str(user_id), 
                             error=str(e))
            
            logger.info("Password changed successfully", user_id=str(user_id))
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error("Failed to change password", 
                        user_id=str(user_id), 
                        error=str(e))
            return False
    
    async def resend_verification_code(self, email: str) -> bool:
        """
        Resend email verification code.
        
        Args:
            email: User email
            
        Returns:
            True if sent successfully
        """
        
        try:
            # Get user
            stmt = select(User).where(User.email == email.lower())
            result = await self.db.execute(stmt)
            user = result.scalar_one_or_none()
            
            if not user:
                return False
            
            if user.is_verified:
                return True  # Already verified, no need to send
            
            # Generate new code
            verification_code = self._generate_verification_code()
            verification_expires = datetime.now(timezone.utc) + timedelta(hours=24)
            
            user.verification_code = verification_code
            user.verification_expires_at = verification_expires
            
            await self.db.commit()
            
            # Send email
            await self.email_service.send_verification_email(
                recipient_email=user.email,
                user_name=f"{user.first_name} {user.last_name}",
                verification_code=verification_code
            )
            
            logger.info("Verification code resent", user_id=str(user.id))
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error("Failed to resend verification code", 
                        email=email, 
                        error=str(e))
            return False