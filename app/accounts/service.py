"""
Authentication Service
Raw PostgreSQL queries for user management
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple
import structlog

from app.infrastructure.postgres import db_manager
from app.accounts.passwords import hash_password, verify_password, needs_rehash
from app.accounts.tokens import create_access_token, create_refresh_token, verify_token, get_token_expiry
from app.accounts.avatars import AvatarGenerator
from app.crypto.token_digests import token_digest

logger = structlog.get_logger(__name__)


class AuthService:
    """Authentication service using raw SQL queries"""
    
    @staticmethod
    def _write_challenge(cursor, pending_id):
        from app.accounts.challenges import generate_otp, otp_verifier

        code = generate_otp()
        cursor.execute(
            """INSERT INTO registration_challenges (registration_id, verifier, expires_at)
               VALUES (%s, %s, NOW() + INTERVAL '10 minutes')
               ON CONFLICT (registration_id) DO UPDATE
               SET verifier = EXCLUDED.verifier, expires_at = EXCLUDED.expires_at,
                   attempts = 0""",
            (pending_id, otp_verifier(pending_id, code)),
        )
        return code

    @classmethod
    def create_pending_registration(cls, email, password, name=None):
        if not isinstance(password, str) or not 8 <= len(password) <= 1024:
            raise ValueError("Password must contain 8 to 1024 characters")
        if name is not None and (not isinstance(name, str) or len(name) > 255):
            raise ValueError("Name must be at most 255 characters")
        password_hash = hash_password(password)
        with db_manager.get_cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (email,))
            cursor.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cursor.fetchone():
                return None
            cursor.execute("DELETE FROM pending_registrations WHERE email = %s", (email,))
            cursor.execute(
                """INSERT INTO pending_registrations (email, password_hash, name, expires_at)
                   VALUES (%s, %s, %s, NOW() + INTERVAL '24 hours')
                   RETURNING id""", (email, password_hash, name)
            )
            return cls._write_challenge(cursor, cursor.fetchone()["id"])

    @classmethod
    def resend_registration_code(cls, email):
        with db_manager.get_cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (email,))
            cursor.execute(
                """SELECT id FROM pending_registrations
                   WHERE email = %s AND expires_at > NOW() FOR UPDATE""", (email,)
            )
            pending = cursor.fetchone()
            return cls._write_challenge(cursor, pending["id"]) if pending else None

    @staticmethod
    def complete_registration(email, code):
        from hmac import compare_digest
        from app.accounts.challenges import otp_verifier

        if not isinstance(code, str) or len(code) != 6 or not code.isascii() or not code.isdecimal():
            return None
        with db_manager.get_cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (email,))
            cursor.execute(
                """SELECT p.id, p.email, p.name, p.password_hash, c.verifier
                   FROM pending_registrations p
                   JOIN registration_challenges c ON c.registration_id = p.id
                   WHERE p.email = %s AND p.expires_at > NOW()
                     AND c.expires_at > NOW() AND c.attempts < 5
                   FOR UPDATE OF p, c""", (email,)
            )
            pending = cursor.fetchone()
            if not pending:
                return None
            if not compare_digest(pending["verifier"], otp_verifier(pending["id"], code)):
                cursor.execute(
                    """UPDATE registration_challenges SET attempts = attempts + 1
                       WHERE registration_id = %s""", (pending["id"],)
                )
                return None
            cursor.execute(
                """INSERT INTO users (email, name, password_hash, role, is_active, email_verified)
                   VALUES (%s, %s, %s, 'NORMAL_USER', TRUE, TRUE)
                   ON CONFLICT (email) DO NOTHING RETURNING id, email, name, role""",
                (email, pending["name"], pending["password_hash"]),
            )
            user = cursor.fetchone()
            cursor.execute("DELETE FROM pending_registrations WHERE id = %s", (pending["id"],))
            return dict(user) if user else None

    @staticmethod
    def begin_password_reset(email):
        from app.accounts.challenges import generate_otp, otp_verifier

        with db_manager.get_cursor() as cursor:
            cursor.execute(
                """SELECT id FROM users WHERE email = %s AND email_verified
                   AND is_active FOR UPDATE""", (email,)
            )
            user = cursor.fetchone()
            if not user:
                return None
            code = generate_otp()
            request_id = str(uuid.uuid4())
            cursor.execute(
                """INSERT INTO password_reset_challenges (user_id, request_id, verifier, expires_at)
                   VALUES (%s, %s, %s, NOW() + INTERVAL '10 minutes')
                   ON CONFLICT (user_id) DO UPDATE SET request_id = EXCLUDED.request_id,
                       verifier = EXCLUDED.verifier, expires_at = EXCLUDED.expires_at, attempts = 0""",
                (user["id"], request_id, otp_verifier(request_id, code, "password-reset")),
            )
            return code

    @staticmethod
    def reset_password(email, code, password):
        from hmac import compare_digest
        from app.accounts.challenges import otp_verifier

        if not isinstance(password, str) or not 8 <= len(password) <= 1024:
            raise ValueError("Password must contain 8 to 1024 characters")
        if not isinstance(code, str) or len(code) != 6 or not code.isascii() or not code.isdecimal():
            return False
        with db_manager.get_cursor() as cursor:
            cursor.execute(
                """SELECT id FROM users WHERE email = %s AND email_verified
                   AND is_active FOR UPDATE""", (email,)
            )
            user = cursor.fetchone()
            if not user:
                return False
            cursor.execute(
                """SELECT request_id, verifier FROM password_reset_challenges
                   WHERE user_id = %s AND attempts < 5 AND expires_at > NOW() FOR UPDATE""",
                (user["id"],),
            )
            challenge = cursor.fetchone()
            if not challenge:
                return False
            if not compare_digest(challenge["verifier"], otp_verifier(challenge["request_id"], code, "password-reset")):
                cursor.execute(
                    "UPDATE password_reset_challenges SET attempts = attempts + 1 WHERE user_id = %s",
                    (user["id"],),
                )
                return False
            cursor.execute("UPDATE users SET password_hash = %s WHERE id = %s",
                           (hash_password(password), user["id"]))
            cursor.execute("UPDATE refresh_tokens SET revoked = TRUE WHERE user_id = %s", (user["id"],))
            cursor.execute("DELETE FROM password_reset_challenges WHERE user_id = %s", (user["id"],))
            return True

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
                    SELECT id, email, name, password_hash, role, is_active, email_verified
                    FROM users
                    WHERE email = %s FOR UPDATE
                    """,
                    (email,)
                )
                
                user = cursor.fetchone()
                
                if not user:
                    logger.warning("Login attempt for non-existent user", email=email)
                    raise ValueError("Invalid email or password")
                
                # Check if user is active
                if not user['is_active'] or not user['email_verified']:
                    logger.warning("Login attempt for inactive user", user_id=user['id'])
                    raise ValueError("Invalid email or password")
                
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
                family_id = str(uuid.uuid4())
                token_data = {
                    "sid": family_id,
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
                    INSERT INTO refresh_tokens (id, user_id, token, expires_at, created_at, family_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (refresh_token_id, user['id'], token_digest(refresh_token), expires_at, datetime.now(timezone.utc), family_id)
                )
                
                # Get full user profile including name fields
                cursor.execute(
                    """
                    SELECT id, email, name, role, first_name, last_name, profile_picture_url, created_at
                    FROM users
                    WHERE id = %s
                    """,
                    (user['id'],)
                )
                full_user = cursor.fetchone()
                
                logger.info("User logged in successfully", user_id=user['id'], email=user['email'])
                
                return {
                    'access_token': access_token,
                    'refresh_token': refresh_token,
                    'token_type': 'bearer',
                    'user': {
                        'user_id': full_user['id'],
                        'email': full_user['email'],
                        'name': full_user.get('name'),
                        'role': full_user['role'],
                        'first_name': full_user.get('first_name'),
                        'last_name': full_user.get('last_name'),
                        'profile_picture_url': full_user.get('profile_picture_url'),
                        'created_at': full_user['created_at'].isoformat() if full_user.get('created_at') else None
                    }
                }
                
        except ValueError:
            raise
        except Exception as e:
            logger.error("Login failed", error=str(e), email=email)
            raise Exception(f"Login failed: {str(e)}")
    
    @staticmethod
    def refresh_access_token(refresh_token):
        payload = verify_token(refresh_token, token_type="refresh")
        if not payload or not payload.get("sid"):
            raise ValueError("Invalid or expired session")
        with db_manager.get_cursor() as cursor:
            cursor.execute(
                """SELECT id, email, role FROM users WHERE id = %s
                   AND is_active AND email_verified FOR UPDATE""", (payload["sub"],)
            )
            user = cursor.fetchone()
            if not user:
                raise ValueError("Invalid or expired session")
            cursor.execute(
                """SELECT id, revoked FROM refresh_tokens
                   WHERE token = %s AND user_id = %s AND family_id = %s AND expires_at > NOW()
                   FOR UPDATE""",
                (token_digest(refresh_token), user["id"], payload["sid"]),
            )
            token = cursor.fetchone()
            if not token:
                raise ValueError("Invalid or expired session")
            if token["revoked"]:
                cursor.execute(
                    "UPDATE refresh_tokens SET revoked = TRUE WHERE family_id = %s AND user_id = %s",
                    (payload["sid"], user["id"]),
                )
            else:
                cursor.execute("UPDATE refresh_tokens SET revoked = TRUE WHERE id = %s", (token["id"],))
                token_data = {"sub": user["id"], "email": user["email"],
                              "role": user["role"], "sid": payload["sid"]}
                next_refresh = create_refresh_token(token_data)
                cursor.execute(
                    """INSERT INTO refresh_tokens (user_id, token, family_id, expires_at)
                       VALUES (%s, %s, %s, %s)""",
                    (user["id"], token_digest(next_refresh), payload["sid"], get_token_expiry()),
                )
                return {"access_token": create_access_token(token_data),
                        "refresh_token": next_refresh, "token_type": "bearer"}
        raise ValueError("Invalid or expired session")

    @staticmethod
    def is_live_session(user_id, family_id):
        with db_manager.get_cursor() as cursor:
            cursor.execute(
                """SELECT 1 FROM refresh_tokens WHERE user_id = %s AND family_id = %s
                   AND NOT revoked AND expires_at > NOW() LIMIT 1""",
                (user_id, family_id),
            )
            return cursor.fetchone() is not None

    @staticmethod
    def logout(user_id, family_id):
        with db_manager.get_cursor() as cursor:
            cursor.execute("SELECT id FROM users WHERE id = %s FOR UPDATE", (user_id,))
            cursor.execute(
                "UPDATE refresh_tokens SET revoked = TRUE WHERE user_id = %s AND family_id = %s",
                (user_id, family_id),
            )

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
                    SELECT id, email, name, role, is_active, created_at, last_login_at,
                           first_name, last_name, profile_picture_url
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
                        'last_login_at': user['last_login_at'].isoformat() if user['last_login_at'] else None,
                        'first_name': user.get('first_name'),
                        'last_name': user.get('last_name'),
                        'profile_picture_url': user.get('profile_picture_url')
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
                    "SELECT id, password_hash FROM users WHERE id = %s FOR UPDATE",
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
                
                cursor.execute("DELETE FROM password_reset_challenges WHERE user_id = %s", (user_id,))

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
    def update_profile(
        user_id: str,
        name: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Update user profile (name, first_name, last_name).
        
        Args:
            user_id: User UUID
            name: Legacy display name (optional)
            first_name: User's first name (optional)
            last_name: User's last name (optional)
            
        Returns:
            Updated user dictionary with avatar data
            
        Raises:
            ValueError: If validation fails
        """
        # Validate inputs
        if first_name and len(first_name) > 100:
            raise ValueError("First name cannot exceed 100 characters")
        if last_name and len(last_name) > 100:
            raise ValueError("Last name cannot exceed 100 characters")
        if name and len(name) > 128:
            raise ValueError("Name cannot exceed 128 characters")
        
        # Strip whitespace
        if first_name:
            first_name = first_name.strip()
        if last_name:
            last_name = last_name.strip()
        if name:
            name = name.strip()
        
        try:
            with db_manager.get_cursor() as cursor:
                # Build dynamic update query
                updates = []
                params = []
                
                if name is not None:
                    updates.append("name = %s")
                    params.append(name)
                if first_name is not None:
                    updates.append("first_name = %s")
                    params.append(first_name)
                if last_name is not None:
                    updates.append("last_name = %s")
                    params.append(last_name)
                
                if not updates:
                    raise ValueError("No fields to update")
                
                updates.append("updated_at = %s")
                params.append(datetime.now(timezone.utc))
                params.append(user_id)
                
                query = f"""
                    UPDATE users 
                    SET {', '.join(updates)}
                    WHERE id = %s
                    RETURNING id, email, name, first_name, last_name, role, is_active, created_at, profile_picture_url
                """
                
                cursor.execute(query, params)
                user = cursor.fetchone()
                
                if not user:
                    raise ValueError("User not found")
                
                logger.info("User profile updated", user_id=user_id, updates=updates)
                
                # Generate avatar data
                avatar_data = AvatarGenerator.get_avatar_data(
                    first_name=user.get('first_name'),
                    last_name=user.get('last_name'),
                    email=user['email'],
                    profile_picture_url=user.get('profile_picture_url')
                )
                
                return {
                    'user_id': user['id'],
                    'email': user['email'],
                    'name': user.get('name'),
                    'first_name': user.get('first_name'),
                    'last_name': user.get('last_name'),
                    'role': user['role'],
                    'is_active': user['is_active'],
                    'created_at': user['created_at'].isoformat() if user['created_at'] else None,
                    'profile_picture_url': user.get('profile_picture_url'),
                    'avatar': avatar_data
                }
                
        except ValueError:
            raise
        except Exception as e:
            logger.error("Profile update failed", error=str(e), user_id=user_id)
            raise Exception(f"Profile update failed: {str(e)}")
    
    @staticmethod
    def update_profile_picture(user_id: str, picture_url: str) -> Dict[str, Any]:
        """
        Update user profile picture URL.
        
        Args:
            user_id: User UUID
            picture_url: URL/path to profile picture
            
        Returns:
            Updated user dictionary with avatar data
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users 
                    SET profile_picture_url = %s, updated_at = %s
                    WHERE id = %s
                    RETURNING id, email, name, first_name, last_name, role, profile_picture_url
                    """,
                    (picture_url, datetime.now(timezone.utc), user_id)
                )
                
                user = cursor.fetchone()
                
                if not user:
                    raise ValueError("User not found")
                
                logger.info("Profile picture updated", user_id=user_id)
                
                # Generate avatar data
                avatar_data = AvatarGenerator.get_avatar_data(
                    first_name=user.get('first_name'),
                    last_name=user.get('last_name'),
                    email=user['email'],
                    profile_picture_url=picture_url
                )
                
                return {
                    'user_id': user['id'],
                    'email': user['email'],
                    'name': user.get('name'),
                    'first_name': user.get('first_name'),
                    'last_name': user.get('last_name'),
                    'role': user['role'],
                    'profile_picture_url': picture_url,
                    'avatar': avatar_data
                }
                
        except Exception as e:
            logger.error("Profile picture update failed", error=str(e), user_id=user_id)
            raise Exception(f"Profile picture update failed: {str(e)}")
    
    @staticmethod
    def delete_profile_picture(user_id: str) -> Dict[str, Any]:
        """
        Remove user profile picture.
        
        Args:
            user_id: User UUID
            
        Returns:
            Updated user dictionary with avatar data
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE users 
                    SET profile_picture_url = NULL, updated_at = %s
                    WHERE id = %s
                    RETURNING id, email, name, first_name, last_name, role
                    """,
                    (datetime.now(timezone.utc), user_id)
                )
                
                user = cursor.fetchone()
                
                if not user:
                    raise ValueError("User not found")
                
                logger.info("Profile picture deleted", user_id=user_id)
                
                # Generate avatar data (will use initials)
                avatar_data = AvatarGenerator.get_avatar_data(
                    first_name=user.get('first_name'),
                    last_name=user.get('last_name'),
                    email=user['email'],
                    profile_picture_url=None
                )
                
                return {
                    'user_id': user['id'],
                    'email': user['email'],
                    'name': user.get('name'),
                    'first_name': user.get('first_name'),
                    'last_name': user.get('last_name'),
                    'role': user['role'],
                    'profile_picture_url': None,
                    'avatar': avatar_data
                }
                
        except Exception as e:
            logger.error("Profile picture deletion failed", error=str(e), user_id=user_id)
            raise Exception(f"Profile picture deletion failed: {str(e)}")
