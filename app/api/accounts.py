"""Routes for accounts."""
import os
from hmac import digest as keyed_digest

import structlog
from flask import g, jsonify, request
from flask_limiter.util import get_remote_address

from app.accounts.access import require_auth
from app.accounts.challenges import validate_gmail_address
from app.accounts.service import AuthService
from app.infrastructure.postgres import db_manager
from app.notifications import smtp
from app.settings import settings

logger = structlog.get_logger(__name__)


def register_routes(app, limiter):
    def registration_email():
        data = request.get_json(silent=True)
        email = data.get("email") if isinstance(data, dict) else None
        if not isinstance(email, str) or not validate_gmail_address(email):
            return None, data
        return email.strip().lower(), data

    def email_rate_key():
        data = request.get_json(silent=True)
        email = data.get("email") if isinstance(data, dict) else None
        if not isinstance(email, str) or len(email) > 255:
            return get_remote_address()
        return keyed_digest(settings.SESSION_SECRET.encode(), email.strip().lower().encode(), "sha256").hex()

    def send_registration_code(email, code):
        if code is not None:
            try:
                smtp.send_otp_email(email, code, expiry_minutes=10)
            except Exception:
                logger.warning("Registration email delivery failed")
                return jsonify(error="Email delivery is temporarily unavailable",
                               requiresVerification=True, otpSent=False), 503
        return jsonify(message="If eligible, this address will receive a verification code.",
                       email=email, requiresVerification=True, otpSent=True), 202

    @app.route('/auth/register', methods=['POST'])
    @limiter.limit("20 per 15 minutes")
    @limiter.limit("4 per 15 minutes", key_func=email_rate_key, override_defaults=False)
    def register():
        email, data = registration_email()
        if not email:
            return jsonify(error="A valid Gmail address is required"), 400
        try:
            code = AuthService.create_pending_registration(email, data.get("password"), data.get("name"))
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        return send_registration_code(email, code)

    @app.route('/auth/verify-otp', methods=['POST'])
    @limiter.limit("10 per 15 minutes")
    def verify_otp_endpoint():
        email, data = registration_email()
        if not email:
            return jsonify(error="A valid Gmail address is required"), 400
        user = AuthService.complete_registration(email, data.get("otp"))
        if user is None:
            return jsonify(error="Invalid or expired verification code"), 400
        return jsonify(message="Email verified. You can now log in.", verified=True, user=user)

    @app.route('/auth/resend-otp', methods=['POST'])
    @limiter.limit("5 per 15 minutes")
    @limiter.limit("3 per 15 minutes", key_func=email_rate_key, override_defaults=False)
    def resend_otp_endpoint():
        email, _ = registration_email()
        if not email:
            return jsonify(error="A valid Gmail address is required"), 400
        return send_registration_code(email, AuthService.resend_registration_code(email))

    @app.route('/auth/password-reset/request', methods=['POST'])
    @limiter.limit("10 per 15 minutes")
    @limiter.limit("3 per 15 minutes", key_func=email_rate_key, override_defaults=False)
    def request_password_reset():
        email, _ = registration_email()
        if email:
            code = AuthService.begin_password_reset(email)
            if code:
                try:
                    smtp.send_password_reset_email(email, code)
                except Exception:
                    logger.warning("Password reset email delivery failed")
        return jsonify(message="If eligible, this address will receive a password reset code."), 202

    @app.route('/auth/password-reset/confirm', methods=['POST'])
    @limiter.limit("15 per 15 minutes")
    @limiter.limit("8 per 15 minutes", key_func=email_rate_key, override_defaults=False)
    def confirm_password_reset():
        email, data = registration_email()
        if not email:
            return jsonify(error="Invalid or expired password reset code"), 400
        try:
            valid = AuthService.reset_password(email, data.get("otp"), data.get("password"))
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        if not valid:
            return jsonify(error="Invalid or expired password reset code"), 400
        return "", 204

    @app.route('/auth/login', methods=['POST'])
    @limiter.limit("50 per 15 minutes")
    @limiter.limit("12 per 15 minutes", key_func=email_rate_key, override_defaults=False)
    def login():
        """Login and receive access/refresh tokens. Requires completed registration and email verification."""
        try:
            data = request.get_json()

            if not data:
                return jsonify({'error': 'Request body is required'}), 400

            email = data.get('email')
            password = data.get('password')

            if not isinstance(email, str) or not isinstance(password, str) or not 0 < len(password) <= 1024:
                return jsonify(error='Invalid email or password'), 400

            # Login user
            result = AuthService.login_user(email, password)

            return jsonify(result), 200

        except ValueError as e:
            return jsonify({'error': str(e)}), 401
        except Exception as e:
            logger.error("Login endpoint error", error=str(e))
            return jsonify({'error': 'Login failed'}), 500

    @app.route('/auth/refresh', methods=['POST'])
    @limiter.limit("100 per 15 minutes")
    def refresh():
        """Refresh access token using refresh token."""
        try:
            data = request.get_json()

            if not data:
                return jsonify({'error': 'Request body is required'}), 400

            refresh_token = data.get('refresh_token')

            if not refresh_token:
                return jsonify({'error': 'Refresh token is required'}), 400

            # Refresh access token
            result = AuthService.refresh_access_token(refresh_token)

            return jsonify(result), 200

        except ValueError as e:
            return jsonify({'error': str(e)}), 401
        except Exception as e:
            logger.error("Token refresh endpoint error", error=str(e))
            return jsonify({'error': 'Token refresh failed'}), 500

    @app.route('/auth/logout', methods=['POST'])
    @require_auth
    def logout():
        AuthService.logout(g.user_id, g.session_family)
        return "", 204

    @app.route('/auth/me', methods=['GET'])
    @require_auth
    def get_current_user():
        """Get current authenticated user information."""
        return jsonify({
            'user': g.current_user
        }), 200

    @app.route('/auth/change-password', methods=['POST'])
    @require_auth
    def change_password():
        """Change user password."""
        try:
            data = request.get_json()

            if not data:
                return jsonify({'error': 'Request body is required'}), 400

            current_password = data.get('current_password')
            new_password = data.get('new_password')

            if not current_password or not new_password:
                return jsonify({
                    'error': 'Current password and new password are required'
                }), 400

            # Change password
            AuthService.change_password(g.user_id, current_password, new_password)

            return jsonify({
                'message': 'Password changed successfully',
                'note': 'All refresh tokens have been revoked. Please login again.'
            }), 200

        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            logger.error("Change password endpoint error", error=str(e))
            return jsonify({'error': 'Password change failed'}), 500

    @app.route('/auth/profile', methods=['PATCH'])
    @require_auth
    def update_profile():
        """Update user profile (name, first_name, last_name)."""
        try:
            data = request.get_json()

            if not data:
                return jsonify({'error': 'Request body is required'}), 400

            # Extract profile fields
            name = data.get('name')
            first_name = data.get('first_name')
            last_name = data.get('last_name')

            # At least one field must be provided
            if not any([name, first_name, last_name]):
                return jsonify({'error': 'At least one field (name, first_name, last_name) is required'}), 400

            # Update profile
            user = AuthService.update_profile(
                g.user_id,
                name=name,
                first_name=first_name,
                last_name=last_name
            )

            return jsonify({
                'message': 'Profile updated successfully',
                'user': user
            }), 200

        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            logger.error("Update profile endpoint error", error=str(e))
            return jsonify({'error': 'Profile update failed'}), 500

    @app.route('/auth/profile/picture', methods=['POST'])
    @require_auth
    def upload_profile_picture():
        """Upload profile picture."""
        try:
            # Check if file was uploaded
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400

            file = request.files['file']

            if file.filename == '':
                return jsonify({'error': 'No file selected'}), 400

            # Validate file type
            allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
            file_ext = file.filename.rsplit('.', 1)[1].lower() if '.' in file.filename else ''

            if file_ext not in allowed_extensions:
                return jsonify({'error': f'Invalid file type. Allowed: {", ".join(allowed_extensions)}'}), 400

            # Validate file size (max 5MB)
            file.seek(0, os.SEEK_END)
            file_size = file.tell()
            file.seek(0)

            if file_size > 5 * 1024 * 1024:
                return jsonify({'error': 'File size exceeds 5MB limit'}), 400

            # Create upload directory if it doesn't exist
            upload_dir = os.path.join(os.getcwd(), 'data', 'profile_pictures')
            os.makedirs(upload_dir, exist_ok=True)

            # Generate unique filename
            import uuid as uuid_lib
            filename = f"{g.user_id}_{uuid_lib.uuid4().hex[:8]}.{file_ext}"
            file_path = os.path.join(upload_dir, filename)

            # Save file
            file.save(file_path)

            # Update database with file path (relative path for portability)
            relative_path = f"/data/profile_pictures/{filename}"
            user = AuthService.update_profile_picture(g.user_id, relative_path)

            return jsonify({
                'message': 'Profile picture uploaded successfully',
                'user': user
            }), 200

        except Exception as e:
            logger.error("Upload profile picture error", error=str(e))
            return jsonify({'error': 'Failed to upload profile picture'}), 500

    @app.route('/auth/profile/picture', methods=['DELETE'])
    @require_auth
    def delete_profile_picture():
        """Delete profile picture."""
        try:
            user = AuthService.delete_profile_picture(g.user_id)

            return jsonify({
                'message': 'Profile picture deleted successfully',
                'user': user
            }), 200

        except Exception as e:
            logger.error("Delete profile picture error", error=str(e))
            return jsonify({'error': 'Failed to delete profile picture'}), 500

    @app.route('/heartbeat', methods=['POST'])
    @require_auth
    def heartbeat():
        """
        Update user's last activity timestamp for online status tracking.
        Should be called periodically by frontend.
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "UPDATE users SET last_login_at = CURRENT_TIMESTAMP WHERE id = %s",
                    (g.user_id,)
                )
            return jsonify({'status': 'ok'}), 200
        except Exception as e:
            logger.error("Heartbeat failed", error=str(e), user_id=g.user_id)
            return jsonify({'error': 'Heartbeat failed'}), 500
