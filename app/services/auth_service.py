"""
Authentication Service
Raw PostgreSQL queries for user management
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple
import structlog

from ..database import db_manager
from ..utils.password import hash_password, verify_password, needs_rehash
from ..utils.jwt_utils import create_access_token, create_refresh_token, verify_token, get_token_expiry

logger = structlog.get_logger(__name__)


class AuthService:
    """Authentication service using raw SQL queries"""
    
    @staticmethod
    def register_user(email: str, password: str, role: str = 'NORMAL_USER') -> Dict[str, Any]:
        """
        Register a new user.
        
        Args:
            email: User email (must be unique)
            password: Plain text password
            role: User role (NORMAL_USER or ADMIN)
            
        Returns:
            Dictionary with user information
            
        Raises:
            ValueError: If validation fails
            Exception: If user already exists or database error
        """
        # Validate inputs
        if not email or not password:
            raise ValueError("Email and password are required")
        
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters long")
        
        email = email.lower().strip()
        
        # Hash password
        try:
            password_hash = hash_password(password)
        except Exception as e:
            logger.error("Password hashing failed", error=str(e))
            raise ValueError("Failed to hash password")
        
        # Insert user into database
        try:
            with db_manager.get_cursor() as cursor:
                # Check if user exists
                cursor.execute(
                    "SELECT id FROM users WHERE email = %s",
                    (email,)
                )
                if cursor.fetchone():
                    raise ValueError(f"User with email {email} already exists")
                
                # Insert new user
                user_id = str(uuid.uuid4())
                cursor.execute(
                    """
                    INSERT INTO users (id, email, password_hash, role, is_active, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id, email, role, is_active, created_at
                    """,
                    (user_id, email, password_hash, role, True, datetime.now(timezone.utc))
                )
                
                user = cursor.fetchone()
                
                if not user:
                    raise Exception("Failed to create user")
                
                logger.info("User registered successfully", user_id=user['id'], email=user['email'])
                
                return {
                    'user_id': user['id'],
                    'email': user['email'],
                    'role': user['role'],
                    'is_active': user['is_active'],
                    'created_at': user['created_at'].isoformat()
                }
                
        except ValueError:
            raise
        except Exception as e:
            logger.error("User registration failed", error=str(e), email=email)
            raise Exception(f"Registration failed: {str(e)}")
    
    @staticmethod
    def login_user(email: str, password: str) -> Dict[str, Any]:
        """
        Authenticate user and generate tokens.
        
        Args:
            email: User email
            password: Plain text password
            
        Returns:
            Dictionary with access_token, refresh_token, and user info
            
        Raises:
            ValueError: If credentials are invalid
        """
        email = email.lower().strip()
        
        try:
            with db_manager.get_cursor() as cursor:
                # Get user by email
                cursor.execute(
                    """
                    SELECT id, email, password_hash, role, is_active
                    FROM users
                    WHERE email = %s
                    """,
                    (email,)
                )
                
                user = cursor.fetchone()
                
                if not user:
                    logger.warning("Login attempt for non-existent user", email=email)
                    raise ValueError("Invalid email or password")
                
                # Check if user is active
                if not user['is_active']:
                    logger.warning("Login attempt for inactive user", user_id=user['id'])
                    raise ValueError("Account is inactive")
                
                # Verify password
                if not verify_password(password, user['password_hash']):
                    logger.warning("Invalid password attempt", user_id=user['id'])
                    raise ValueError("Invalid email or password")
                
                # Check if password needs rehash
                if needs_rehash(user['password_hash']):
                    new_hash = hash_password(password)
                    cursor.execute(
                        "UPDATE users SET password_hash = %s WHERE id = %s",
                        (new_hash, user['id'])
                    )
                    logger.info("Password rehashed with new parameters", user_id=user['id'])
                
                # Update last login
                cursor.execute(
                    "UPDATE users SET last_login_at = %s WHERE id = %s",
                    (datetime.now(timezone.utc), user['id'])
                )
                
                # Generate tokens
                token_data = {
                    "sub": user['id'],
                    "email": user['email'],
                    "role": user['role']
                }
                
                access_token = create_access_token(token_data)
                refresh_token = create_refresh_token(token_data)
                
                # Store refresh token in database
                refresh_token_id = str(uuid.uuid4())
                expires_at = get_token_expiry()
                
                cursor.execute(
                    """
                    INSERT INTO refresh_tokens (id, user_id, token, expires_at, created_at)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (refresh_token_id, user['id'], refresh_token, expires_at, datetime.now(timezone.utc))
                )
                
                logger.info("User logged in successfully", user_id=user['id'], email=user['email'])
                
                return {
                    'access_token': access_token,
                    'refresh_token': refresh_token,
                    'token_type': 'bearer',
                    'user': {
                        'user_id': user['id'],
                        'email': user['email'],
                        'role': user['role']
                    }
                }
                
        except ValueError:
            raise
        except Exception as e:
            logger.error("Login failed", error=str(e), email=email)
            raise Exception(f"Login failed: {str(e)}")
    
    @staticmethod
    def refresh_access_token(refresh_token: str) -> Dict[str, str]:
        """
        Generate new access token from refresh token.
        
        Args:
            refresh_token: Valid refresh token
            
        Returns:
            Dictionary with new access_token
            
        Raises:
            ValueError: If refresh token is invalid
        """
        # Verify refresh token
        payload = verify_token(refresh_token, token_type="refresh")
        
        if not payload:
            raise ValueError("Invalid or expired refresh token")
        
        try:
            with db_manager.get_cursor() as cursor:
                # Check if refresh token exists and is not revoked
                cursor.execute(
                    """
                    SELECT id, user_id, expires_at, revoked
                    FROM refresh_tokens
                    WHERE token = %s
                    """,
                    (refresh_token,)
                )
                
                token_record = cursor.fetchone()
                
                if not token_record:
                    raise ValueError("Refresh token not found")
                
                if token_record['revoked']:
                    raise ValueError("Refresh token has been revoked")
                
                if token_record['expires_at'] < datetime.now(timezone.utc):
                    raise ValueError("Refresh token has expired")
                
                # Get user info
                cursor.execute(
                    "SELECT id, email, role, is_active FROM users WHERE id = %s",
                    (token_record['user_id'],)
                )
                
                user = cursor.fetchone()
                
                if not user or not user['is_active']:
                    raise ValueError("User not found or inactive")
                
                # Generate new access token
                token_data = {
                    "sub": user['id'],
                    "email": user['email'],
                    "role": user['role']
                }
                
                access_token = create_access_token(token_data)
                
                logger.info("Access token refreshed", user_id=user['id'])
                
                return {
                    'access_token': access_token,
                    'token_type': 'bearer'
                }
                
        except ValueError:
            raise
        except Exception as e:
            logger.error("Token refresh failed", error=str(e))
            raise Exception(f"Token refresh failed: {str(e)}")
    
    @staticmethod
    def get_user_by_id(user_id: str) -> Optional[Dict[str, Any]]:
        """
        Get user information by ID.
        
        Args:
            user_id: User UUID
            
        Returns:
            User dictionary or None if not found
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, email, name, role, is_active, created_at, last_login_at
                    FROM users
                    WHERE id = %s
                    """,
                    (user_id,)
                )
                
                user = cursor.fetchone()
                
                if user:
                    return {
                        'user_id': user['id'],
                        'email': user['email'],
                        'name': user.get('name'),
                        'role': user['role'],
                        'is_active': user['is_active'],
                        'created_at': user['created_at'].isoformat() if user['created_at'] else None,
                        'last_login_at': user['last_login_at'].isoformat() if user['last_login_at'] else None
                    }
                
                return None
                
        except Exception as e:
            logger.error("Failed to get user", error=str(e), user_id=user_id)
            return None
    
    @staticmethod
    def change_password(user_id: str, current_password: str, new_password: str) -> bool:
        """
        Change user password.
        
        Args:
            user_id: User UUID
            current_password: Current password for verification
            new_password: New password
            
        Returns:
            True if successful
            
        Raises:
            ValueError: If validation fails
        """
        if len(new_password) < 8:
            raise ValueError("New password must be at least 8 characters long")
        
        try:
            with db_manager.get_cursor() as cursor:
                # Get user
                cursor.execute(
                    "SELECT id, password_hash FROM users WHERE id = %s",
                    (user_id,)
                )
                
                user = cursor.fetchone()
                
                if not user:
                    raise ValueError("User not found")
                
                # Verify current password
                if not verify_password(current_password, user['password_hash']):
                    raise ValueError("Current password is incorrect")
                
                # Hash new password
                new_hash = hash_password(new_password)
                
                # Update password
                cursor.execute(
                    "UPDATE users SET password_hash = %s, updated_at = %s WHERE id = %s",
                    (new_hash, datetime.now(timezone.utc), user_id)
                )
                
                # Revoke all refresh tokens for security
                cursor.execute(
                    "UPDATE refresh_tokens SET revoked = TRUE WHERE user_id = %s",
                    (user_id,)
                )
                
                logger.info("Password changed successfully", user_id=user_id)
                return True
                
        except ValueError:
            raise
        except Exception as e:
            logger.error("Password change failed", error=str(e), user_id=user_id)
            raise Exception(f"Password change failed: {str(e)}")
    
    @staticmethod
    def update_profile(user_id: str, name: str) -> Dict[str, Any]:
        """
        Update user profile (name).
        
        Args:
            user_id: User UUID
            name: New display name
            
        Returns:
            Updated user dictionary
            
        Raises:
            ValueError: If validation fails
        """
        if not name or len(name.strip()) == 0:
            raise ValueError("Name cannot be empty")
        
        if len(name) > 128:
            raise ValueError("Name cannot exceed 128 characters")
        
        name = name.strip()
        
        try:
            with db_manager.get_cursor() as cursor:
                # Update user name
                cursor.execute(
                    """
                    UPDATE users 
                    SET name = %s, updated_at = %s 
                    WHERE id = %s
                    RETURNING id, email, name, role, is_active, created_at
                    """,
                    (name, datetime.now(timezone.utc), user_id)
                )
                
                user = cursor.fetchone()
                
                if not user:
                    raise ValueError("User not found")
                
                logger.info("User profile updated", user_id=user_id, name=name)
                
                return {
                    'user_id': user['id'],
                    'email': user['email'],
                    'name': user['name'],
                    'role': user['role'],
                    'is_active': user['is_active'],
                    'created_at': user['created_at'].isoformat() if user['created_at'] else None
                }
                
        except ValueError:
            raise
        except Exception as e:
            logger.error("Profile update failed", error=str(e), user_id=user_id)
            raise Exception(f"Profile update failed: {str(e)}")
