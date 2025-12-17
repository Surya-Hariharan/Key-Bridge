"""
Flask application main module
Professional backend with Argon2id password hashing
NO SQLAlchemy - raw PostgreSQL with psycopg2
"""

import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request, g
import structlog
from dotenv import load_dotenv

try:
    from .config.settings import settings
    from .database import db_manager
except ImportError:
    # Handle direct execution
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from app.config.settings import settings
    from app.database import db_manager

logger = structlog.get_logger(__name__)


def create_app():
    """
    Flask application factory.
    Creates and configures the Flask application with database connection pooling.
    """
    # Load environment variables
    env_file = os.getenv('ENV_FILE', 'config/dev.env')
    load_dotenv(env_file)
    
    # Create Flask app
    app = Flask(__name__)
    
    # Load configuration
    app.config['SECRET_KEY'] = settings.JWT_SECRET or 'dev-secret-key-change-me'
    app.config['DB_URL'] = settings.DB_URL
    app.config['DB_POOL_MIN'] = int(os.getenv('DB_POOL_MIN', 1))
    app.config['DB_POOL_MAX'] = int(os.getenv('DB_POOL_MAX', 10))
    
    logger.info("Initializing Flask application", env=settings.APP_ENV)
    
    # Initialize database connection pool (lazy - will connect on first use)
    try:
        db_manager.init_pool(
            database_url=app.config['DB_URL'],
            min_connections=app.config['DB_POOL_MIN'],
            max_connections=app.config['DB_POOL_MAX']
        )
        logger.info("Database connection pool ready")
    except Exception as e:
        logger.warning("Database connection failed - endpoints will return errors", error=str(e))
    
    # Register teardown handler
    @app.teardown_appcontext
    def shutdown_session(exception=None):
        """Close database connections on app teardown."""
        if exception:
            logger.error("Request completed with exception", error=str(exception))
    
    # Register cleanup handler for app shutdown
    import atexit
    
    def cleanup():
        logger.info("Shutting down Flask application")
        db_manager.close_pool()
    
    atexit.register(cleanup)

    
    # ============================================
    # ROUTES
    # ============================================
    
    @app.route('/health', methods=['GET'])
    def health_check():
        """
        Health check endpoint.
        Tests database connectivity and returns status.
        """
        try:
            # Check database connection
            db_status = db_manager.health_check()
            
            response = {
                "status": db_status["status"],
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "service": "key-bridge-backend",
                "database": db_status.get("database", "unknown")
            }
            
            if db_status["status"] == "healthy":
                logger.info("Health check passed")
                return jsonify(response), 200
            else:
                logger.warning("Health check failed", db_status=db_status)
                return jsonify(response), 503
                
        except Exception as e:
            logger.error("Health check error", error=str(e))
            return jsonify({
                "status": "unhealthy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "service": "key-bridge-backend",
                "error": str(e)
            }), 503

    
    @app.route('/api/info', methods=['GET'])
    def api_info():
        """API information endpoint."""
        return jsonify({
            "name": "Key-Bridge Backend",
            "version": "2.0.0",
            "description": "Enhanced Diffie-Hellman with Flask + PostgreSQL",
            "framework": "Flask",
            "database": "PostgreSQL (psycopg2)"
        })
    
    # ============================================
    # AUTHENTICATION ENDPOINTS
    # ============================================
    
    from .services.auth_service import AuthService
    from .utils.decorators import require_auth, admin_only
    
    @app.route('/auth/register', methods=['POST'])
    def register():
        """Register a new user."""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            email = data.get('email')
            password = data.get('password')
            
            if not email or not password:
                return jsonify({'error': 'Email and password are required'}), 400
            
            # Register user (default role: NORMAL_USER)
            user = AuthService.register_user(email, password)
            
            return jsonify({
                'message': 'User registered successfully',
                'user': user
            }), 201
            
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            logger.error("Registration endpoint error", error=str(e))
            return jsonify({'error': 'Registration failed'}), 500
    
    @app.route('/auth/login', methods=['POST'])
    def login():
        """Login and receive access/refresh tokens."""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            email = data.get('email')
            password = data.get('password')
            
            if not email or not password:
                return jsonify({'error': 'Email and password are required'}), 400
            
            # Login user
            result = AuthService.login_user(email, password)
            
            return jsonify(result), 200
            
        except ValueError as e:
            return jsonify({'error': str(e)}), 401
        except Exception as e:
            logger.error("Login endpoint error", error=str(e))
            return jsonify({'error': 'Login failed'}), 500
    
    @app.route('/auth/refresh', methods=['POST'])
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
    
    # ============================================
    # ADMIN ENDPOINTS (Example)
    # ============================================
    
    @app.route('/admin/users', methods=['GET'])
    @require_auth
    @admin_only
    def list_users():
        """Admin-only: List all users."""
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT id, email, role, is_active, created_at, last_login_at
                    FROM users
                    ORDER BY created_at DESC
                    """
                )
                users = cursor.fetchall()
                
                return jsonify({
                    'users': [
                        {
                            'user_id': user['id'],
                            'email': user['email'],
                            'role': user['role'],
                            'is_active': user['is_active'],
                            'created_at': user['created_at'].isoformat() if user['created_at'] else None,
                            'last_login_at': user['last_login_at'].isoformat() if user['last_login_at'] else None
                        }
                        for user in users
                    ],
                    'total': len(users)
                }), 200
                
        except Exception as e:
            logger.error("List users endpoint error", error=str(e))
            return jsonify({'error': 'Failed to list users'}), 500
    
    # ============================================
    # SESSION MANAGEMENT ENDPOINTS
    # ============================================
    
    from .services.session_service import SessionService
    from .utils.audit import AuditLogger
    
    @app.route('/sessions/create', methods=['POST'])
    @require_auth
    def create_session():
        """Create a new session (sender only)."""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            receiver_email = data.get('receiver_email')
            expires_hours = data.get('expires_hours', 24)
            file_name = data.get('file_name')
            file_size = data.get('file_size')
            encrypted_key = data.get('encrypted_key')
            metadata = data.get('metadata')
            
            if not receiver_email:
                return jsonify({'error': 'receiver_email is required'}), 400
            
            # Create session
            session = SessionService.create_session(
                sender_id=g.user_id,
                receiver_email=receiver_email,
                expires_hours=expires_hours,
                file_name=file_name,
                file_size=file_size,
                encrypted_key=encrypted_key,
                metadata=metadata
            )
            
            if not session:
                return jsonify({'error': 'Failed to create session'}), 400
            
            # Log audit event
            AuditLogger.log_session_created(
                user_id=g.user_id,
                session_id=session['session_id'],
                receiver_email=receiver_email,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({
                'message': 'Session created successfully',
                'session': session
            }), 201
            
        except Exception as e:
            logger.error("Create session endpoint error", error=str(e))
            return jsonify({'error': 'Failed to create session'}), 500
    
    @app.route('/sessions/<session_id>/status', methods=['GET'])
    @require_auth
    def get_session_status(session_id):
        """Get session status (sender or receiver only)."""
        try:
            # Get session with authorization check
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                # Log unauthorized access attempt
                AuditLogger.log_unauthorized_access(
                    user_id=g.user_id,
                    session_id=session_id,
                    reason='Session not found or unauthorized',
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent')
                )
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Log access
            AuditLogger.log_session_accessed(
                user_id=g.user_id,
                session_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({'session': session}), 200
            
        except Exception as e:
            logger.error("Get session status endpoint error", error=str(e))
            return jsonify({'error': 'Failed to get session status'}), 500
    
    @app.route('/sessions/<session_id>/suspend', methods=['POST'])
    @require_auth
    def suspend_session(session_id):
        """Suspend a session (sender only)."""
        try:
            data = request.get_json()
            reason = data.get('reason', 'No reason provided') if data else 'No reason provided'
            
            # Suspend session
            success = SessionService.suspend_session(session_id, g.user_id, reason)
            
            if not success:
                # Log unauthorized attempt
                AuditLogger.log_unauthorized_access(
                    user_id=g.user_id,
                    session_id=session_id,
                    reason='Not authorized to suspend or session not found',
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent')
                )
                return jsonify({'error': 'Not authorized to suspend this session'}), 403
            
            # Log suspension
            AuditLogger.log_session_suspended(
                user_id=g.user_id,
                session_id=session_id,
                reason=reason,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({
                'message': 'Session suspended successfully',
                'session_id': session_id
            }), 200
            
        except Exception as e:
            logger.error("Suspend session endpoint error", error=str(e))
            return jsonify({'error': 'Failed to suspend session'}), 500
    
    @app.route('/sessions/<session_id>/activate', methods=['POST'])
    @require_auth
    def activate_session(session_id):
        """Activate a pending session (receiver only)."""
        try:
            success = SessionService.activate_session(session_id, g.user_id)
            
            if not success:
                return jsonify({'error': 'Not authorized or invalid session state'}), 403
            
            AuditLogger.log_event(
                action='SESSION_ACTIVATED',
                resource_type='session',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({'message': 'Session activated successfully'}), 200
            
        except Exception as e:
            logger.error("Activate session endpoint error", error=str(e))
            return jsonify({'error': 'Failed to activate session'}), 500
    
    @app.route('/sessions/<session_id>/complete', methods=['POST'])
    @require_auth
    def complete_session(session_id):
        """Mark session as completed (sender or receiver)."""
        try:
            success = SessionService.complete_session(session_id, g.user_id)
            
            if not success:
                return jsonify({'error': 'Not authorized or invalid session state'}), 403
            
            AuditLogger.log_event(
                action='SESSION_COMPLETED',
                resource_type='session',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({'message': 'Session completed successfully'}), 200
            
        except Exception as e:
            logger.error("Complete session endpoint error", error=str(e))
            return jsonify({'error': 'Failed to complete session'}), 500
    
    @app.route('/sessions/my-sessions', methods=['GET'])
    @require_auth
    def get_my_sessions():
        """Get all sessions for current user."""
        try:
            role = request.args.get('role', 'all')  # 'sender', 'receiver', or 'all'
            status = request.args.get('status')  # Optional status filter
            
            sessions = SessionService.get_user_sessions(g.user_id, role, status)
            
            return jsonify({
                'sessions': sessions,
                'total': len(sessions)
            }), 200
            
        except Exception as e:
            logger.error("Get my sessions endpoint error", error=str(e))
            return jsonify({'error': 'Failed to get sessions'}), 500
    
    @app.route('/sessions/<session_id>/audit', methods=['GET'])
    @require_auth
    @admin_only
    def get_session_audit(session_id):
        """Get audit trail for a session (admin only)."""
        try:
            audit_trail = AuditLogger.get_session_audit_trail(session_id)
            
            return jsonify({
                'session_id': session_id,
                'audit_trail': audit_trail,
                'total_events': len(audit_trail)
            }), 200
            
        except Exception as e:
            logger.error("Get session audit endpoint error", error=str(e))
            return jsonify({'error': 'Failed to get audit trail'}), 500
    
    # ============================================
    # INTERNAL CRYPTO ENDPOINTS (No public API exposure)
    # ============================================
    
    @app.route('/internal/sessions/<session_id>/validate-integrity', methods=['POST'])
    @require_auth
    def validate_session_integrity(session_id):
        """
        Internal endpoint to validate session cryptographic integrity.
        Uses VRH to detect tampering.
        """
        try:
            # Check user has access to this session
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Validate integrity
            validation_result = SessionService.validate_session_integrity(session_id)
            
            # Log validation attempt
            AuditLogger.log_event(
                action='VRH_VALIDATION',
                resource_type='session',
                status='SUCCESS' if validation_result['valid'] else 'FAILURE',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                metadata={
                    'vrh_validated': validation_result['vrh_validated'],
                    'crypto_ready': validation_result['crypto_ready']
                }
            )
            
            return jsonify(validation_result), 200
            
        except Exception as e:
            logger.error("Validate integrity endpoint error", error=str(e))
            return jsonify({'error': 'Validation failed'}), 500
    
    @app.route('/internal/sessions/<session_id>/crypto-status', methods=['GET'])
    @require_auth
    def get_crypto_status(session_id):
        """
        Internal endpoint to check cryptographic setup status.
        Does NOT expose keys, only status.
        """
        try:
            # Check user has access to this session
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Check crypto readiness
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT session_crypto_ready(%s) as ready",
                    (session_id,)
                )
                result = cursor.fetchone()
                crypto_ready = result['ready'] if result else False
                
                # Get public key status (not the keys themselves)
                cursor.execute(
                    """
                    SELECT 
                        (public_a IS NOT NULL) as has_sender_key,
                        (public_b IS NOT NULL) as has_receiver_key,
                        created_at,
                        updated_at
                    FROM dh_keys
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                dh_status = cursor.fetchone()
                
                # Get VRH status
                cursor.execute(
                    """
                    SELECT 
                        (validated_at IS NOT NULL) as validated,
                        validation_attempts,
                        last_validation_at,
                        rounds
                    FROM vrh_records
                    WHERE session_id = %s
                    """,
                    (session_id,)
                )
                vrh_status = cursor.fetchone()
            
            return jsonify({
                'session_id': session_id,
                'crypto_ready': crypto_ready,
                'dh_keys': {
                    'sender_key_present': dh_status['has_sender_key'] if dh_status else False,
                    'receiver_key_present': dh_status['has_receiver_key'] if dh_status else False,
                    'created_at': dh_status['created_at'].isoformat() if dh_status else None
                } if dh_status else None,
                'vrh': {
                    'validated': vrh_status['validated'] if vrh_status else False,
                    'attempts': vrh_status['validation_attempts'] if vrh_status else 0,
                    'last_validation': vrh_status['last_validation_at'].isoformat() if vrh_status and vrh_status['last_validation_at'] else None,
                    'rounds': vrh_status['rounds'] if vrh_status else None
                } if vrh_status else None
            }), 200
            
        except Exception as e:
            logger.error("Get crypto status endpoint error", error=str(e))
            return jsonify({'error': 'Failed to get crypto status'}), 500
    
    logger.info("Flask application initialized successfully")
    return app


# Application factory - creates the app instance
app = create_app()


if __name__ == "__main__":
    # Run Flask development server
    app.run(
        host="0.0.0.0",
        port=int(os.getenv('PORT', 5000)),
        debug=(settings.APP_ENV == "development")
    )
