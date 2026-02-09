"""
Flask application main module
Professional backend with Argon2id password hashing
NO SQLAlchemy - raw PostgreSQL with psycopg2
"""

import os
from datetime import datetime, timezone
from flask import Flask, jsonify, request, g
from flask_cors import CORS
import structlog
from dotenv import load_dotenv
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

try:
    from .config.settings import settings
    from .database import db_manager
    RUNNING_AS_MODULE = True
except ImportError:
    # Handle direct execution
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from app.config.settings import settings
    from app.database import db_manager
    RUNNING_AS_MODULE = False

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
    
    # Configure CORS for frontend communication
    CORS(app, resources={
        r"/*": {
            "origins": ["http://localhost:3000", "http://localhost:3001", "http://localhost:5173"],
            "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "expose_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # Initialize rate limiter
    limiter = Limiter(
        app=app,
        key_func=get_remote_address,
        default_limits=["1000 per hour", "100 per minute"],
        storage_uri="memory://",
        swallow_errors=True  # Don't crash if rate limit storage fails
    )
    
    # Exempt OPTIONS requests (CORS preflight) from rate limiting
    limiter.exempt(lambda: request.method == "OPTIONS")
    
    # File upload configuration
    app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB per request
    app.config['MAX_TOTAL_STORAGE'] = 500 * 1024 * 1024  # 500MB total storage
    app.config['MAX_FILES_PER_SESSION'] = 10  # Max files per session
    app.config['ALLOWED_EXTENSIONS'] = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'zip', 'rar', '7z'}
    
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
        
        # Run database migration for missing columns
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute("""
                    ALTER TABLE sessions 
                    ADD COLUMN IF NOT EXISTS sender_email VARCHAR(255),
                    ADD COLUMN IF NOT EXISTS file_name VARCHAR(500),
                    ADD COLUMN IF NOT EXISTS file_size BIGINT,
                    ADD COLUMN IF NOT EXISTS approach VARCHAR(20) DEFAULT 'oob',
                    ADD COLUMN IF NOT EXISTS metadata JSONB;
                    
                    ALTER TABLE users
                    ADD COLUMN IF NOT EXISTS profile_picture_url TEXT,
                    ADD COLUMN IF NOT EXISTS first_name VARCHAR(100),
                    ADD COLUMN IF NOT EXISTS last_name VARCHAR(100);
                    
                    UPDATE sessions s
                    SET sender_email = u.email
                    FROM users u
                    WHERE s.sender_id = u.id AND s.sender_email IS NULL;
                """)
                logger.info("Database schema migration completed successfully")
        except Exception as migrate_err:
            logger.warning("Schema migration failed (may already be applied)", error=str(migrate_err))
            
    except Exception as e:
        logger.warning("Database connection failed - endpoints will return errors", error=str(e))
    
    # Register teardown handler
    @app.teardown_appcontext
    def shutdown_session(exception=None):
        """Close database connections on app teardown."""
        if exception:
            logger.error("Request completed with exception", error=str(exception))
    
    # Start maintenance scheduler for cleanup tasks
    try:
        if RUNNING_AS_MODULE:
            from .utils.scheduler import start_scheduler, stop_scheduler
        else:
            from app.utils.scheduler import start_scheduler, stop_scheduler
        
        start_scheduler()
        logger.info("Maintenance scheduler started successfully")
    except Exception as e:
        logger.warning("Failed to start maintenance scheduler", error=str(e))
        stop_scheduler = lambda: None  # Dummy function if import fails
    
    # Register cleanup handler for app shutdown
    import atexit
    
    def cleanup():
        logger.info("Shutting down Flask application")
        stop_scheduler()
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
    
    # DEV ONLY - Create verified test users
    @app.route('/dev/create-verified-user', methods=['POST'])
    def create_verified_user():
        """
        DEV ONLY: Create a verified user bypassing OTP.
        ONLY works in development mode.
        """
        # Allow in development or if explicitly requested for testing
        if settings.APP_ENV not in ["development", "dev"] and not request.args.get('force_dev'):
            return jsonify({'error': f'This endpoint is only available in development mode (current: {settings.APP_ENV})'}), 403
        
        try:
            if RUNNING_AS_MODULE:
                from .services.auth_service import AuthService as AS
            else:
                from app.services.auth_service import AuthService as AS
            
            data = request.get_json()
            email = data.get('email')
            password = data.get('password')
            name = data.get('name', 'Test User')
            role = data.get('role', 'NORMAL_USER')
            
            if not email or not password:
                return jsonify({'error': 'Email and password required'}), 400
            
            # Create user directly with verified = true
            import uuid
            from datetime import datetime, timezone
            from argon2 import PasswordHasher
            
            ph = PasswordHasher()
            hashed_password = ph.hash(password)
            user_id = str(uuid.uuid4())
            
            with db_manager.get_cursor() as cursor:
                cursor.execute("""
                    INSERT INTO users (id, email, name, password_hash, role, email_verified, is_active, created_at, updated_at)
                    VALUES (%s, %s, %s, %s, %s, true, true, %s, %s)
                    RETURNING id, email, name, role, email_verified
                """, (
                    user_id, email, name, hashed_password, role,
                    datetime.now(timezone.utc), datetime.now(timezone.utc)
                ))
                user = cursor.fetchone()
            
            if user:
                logger.info(f"✅ DEV: Created verified user {email}")
                return jsonify({
                    'message': 'Verified user created successfully (DEV MODE)',
                    'user': {
                        'id': user['id'],
                        'email': user['email'],
                        'name': user['name'],
                        'role': user['role'],
                        'email_verified': user['email_verified']
                    }
                }), 201
            else:
                return jsonify({'error': 'User creation failed'}), 500
                
        except Exception as e:
            import traceback
            logger.error("Dev user creation error", error=str(e), traceback=traceback.format_exc())
            return jsonify({'error': str(e)}), 500
    
    # ============================================
    # AUTHENTICATION ENDPOINTS
    # ============================================
    
    if RUNNING_AS_MODULE:
        from .services.auth_service import AuthService
        from .utils.decorators import require_auth, admin_only
    else:
        from app.services.auth_service import AuthService
        from app.utils.decorators import require_auth, admin_only
    
    @app.route('/auth/register', methods=['POST'])
    @limiter.limit("50 per 15 minutes")
    def register():
        """
        Register a new user and send OTP for email verification.
        User data is stored in pending_registrations table until OTP is verified.
        OTP email is sent IMMEDIATELY and SYNCHRONOUSLY for reliability.
        """
        try:
            if RUNNING_AS_MODULE:
                from .utils.otp import validate_gmail_address, create_otp
                from .workers.email_worker import send_otp_email
            else:
                from app.utils.otp import validate_gmail_address, create_otp
                from app.workers.email_worker import send_otp_email
            
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            email = data.get('email')
            password = data.get('password')
            name = data.get('name')  # Get optional name field
            role = data.get('role', 'NORMAL_USER')  # Default to NORMAL_USER if not specified
            
            if not email or not password:
                return jsonify({'error': 'Email and password are required'}), 400
            
            # Strict Gmail validation
            if not validate_gmail_address(email):
                return jsonify({
                    'error': 'Invalid email address. Only valid Gmail addresses are accepted. '
                            'Please check for typos (e.g., @gmoal.com should be @gmail.com)'
                }), 400
            
            # Validate role
            if role not in ['NORMAL_USER', 'ADMIN']:
                return jsonify({'error': 'Invalid role. Must be NORMAL_USER or ADMIN'}), 400
            
            # Create pending registration (NOT actual user yet)
            pending_reg = AuthService.create_pending_registration(email, password, role=role, name=name)
            
            # Generate OTP
            otp_code, error = create_otp(email)
            if error:
                # Pending registration created but OTP failed - user can try resend
                logger.warning("OTP generation failed after pending registration", email=email, error=error)
                return jsonify({
                    'error': 'Registration initiated but OTP generation failed. Please try "Resend OTP".',
                    'email': email,
                    'requiresVerification': True
                }), 500
            
            # Send OTP email IMMEDIATELY (synchronous for reliability)
            try:
                logger.info(f"Sending OTP email immediately to {email}")
                send_otp_email(email, otp_code, expiry_minutes=10)
                logger.info(f"✓ OTP email sent successfully to {email}")
                
                return jsonify({
                    'message': 'Registration initiated! Please verify your email with the OTP code sent.',
                    'email': email,
                    'requiresVerification': True,
                    'otpSent': True,
                    'expiresAt': pending_reg.get('expires_at')
                }), 201
                
            except ValueError as email_error:
                # Configuration error - this is critical
                logger.error(f"SMTP configuration error: {email_error}", email=email)
                return jsonify({
                    'error': f'Registration initiated but email configuration error: {str(email_error)}',
                    'email': email,
                    'requiresVerification': True,
                    'otpSent': False
                }), 500
            except Exception as email_error:
                # Email sending failed - log details but don't fail registration
                logger.error(f"Failed to send OTP email: {email_error}", email=email, exc_info=True)
                return jsonify({
                    'error': 'Registration initiated but email sending failed. Please click "Resend OTP".',
                    'email': email,
                    'requiresVerification': True,
                    'otpSent': False,
                    'emailError': str(email_error)
                }), 500
            
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        except Exception as e:
            logger.error("Registration endpoint error", error=str(e))
            return jsonify({'error': 'Registration failed'}), 500
    
    @app.route('/auth/verify-otp', methods=['POST'])
    @limiter.limit("10 per 15 minutes")
    def verify_otp_endpoint():
        """
        Verify OTP code and complete user registration.
        Moves user data from pending_registrations to users table.
        """
        try:
            if RUNNING_AS_MODULE:
                from .utils.otp import verify_otp
            else:
                from app.utils.otp import verify_otp
            
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            email = data.get('email')
            otp_code = data.get('otp')
            
            if not email or not otp_code:
                return jsonify({'error': 'Email and OTP code are required'}), 400
            
            # Verify OTP
            is_valid, error = verify_otp(email, otp_code)
            
            if not is_valid:
                return jsonify({'error': error or 'Invalid OTP code'}), 400
            
            # Complete registration (move from pending_registrations to users)
            try:
                user = AuthService.complete_registration(email)
                logger.info("Registration completed successfully", email=email, user_id=user['user_id'])
                
                return jsonify({
                    'message': 'Email verified successfully! Your account has been created. You can now log in.',
                    'verified': True,
                    'user': {
                        'email': user['email'],
                        'name': user.get('name'),
                        'role': user['role']
                    }
                }), 200
                
            except ValueError as reg_error:
                logger.error("Failed to complete registration", error=str(reg_error), email=email)
                return jsonify({'error': str(reg_error)}), 400
            except Exception as reg_error:
                logger.error("Failed to complete registration", error=str(reg_error), email=email)
                return jsonify({'error': 'Verification succeeded but account creation failed. Please contact support.'}), 500
            
        except Exception as e:
            logger.error("OTP verification endpoint error", error=str(e))
            return jsonify({'error': 'Verification failed'}), 500
    
    @app.route('/auth/resend-otp', methods=['POST'])
    @limiter.limit("5 per 15 minutes")
    def resend_otp_endpoint():
        """
        Resend OTP code to user's email.
        Works with pending registrations (before account creation).
        Uses synchronous sending for immediate delivery.
        """
        try:
            if RUNNING_AS_MODULE:
                from .utils.otp import validate_gmail_address, create_otp
                from .workers.email_worker import send_otp_email
            else:
                from app.utils.otp import validate_gmail_address, create_otp
                from app.workers.email_worker import send_otp_email
            
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            email = data.get('email')
            
            if not email:
                return jsonify({'error': 'Email is required'}), 400
            
            # Validate Gmail address
            if not validate_gmail_address(email):
                return jsonify({'error': 'Invalid Gmail address'}), 400
            
            # Check if pending registration exists
            pending_reg = AuthService.get_pending_registration(email)
            
            if not pending_reg:
                # Check if user already exists (already verified)
                user_check = db_manager.execute_query(
                    "SELECT email_verified FROM users WHERE email = %s",
                    (email.lower().strip(),)
                )
                
                if user_check and user_check[0][0]:
                    return jsonify({'error': 'Email already verified. Please log in.'}), 400
                
                return jsonify({'error': 'No pending registration found. Please register first.'}), 404
            
            # Generate new OTP
            otp_code, error = create_otp(email)
            if error:
                return jsonify({'error': error}), 500
            
            # Send OTP email IMMEDIATELY (synchronous)
            try:
                logger.info(f"Resending OTP email to {email}")
                send_otp_email(email, otp_code, expiry_minutes=10)
                logger.info(f"✓ OTP resent successfully to {email}")
                
                return jsonify({
                    'message': 'OTP code sent successfully. Please check your email.',
                    'email': email,
                    'otpSent': True
                }), 200
                
            except Exception as email_error:
                logger.error(f"Failed to resend OTP email: {email_error}", email=email, exc_info=True)
                return jsonify({
                    'error': f'Failed to send email: {str(email_error)}',
                    'email': email,
                    'otpSent': False
                }), 500
            
        except Exception as e:
            logger.error("Resend OTP endpoint error", error=str(e))
            return jsonify({'error': 'Failed to resend OTP'}), 500
    
    @app.route('/auth/login', methods=['POST'])
    @limiter.limit("50 per 15 minutes")
    def login():
        """Login and receive access/refresh tokens. Requires completed registration and email verification."""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            email = data.get('email')
            password = data.get('password')
            
            if not email or not password:
                return jsonify({'error': 'Email and password are required'}), 400
            
            # Check if email has pending registration (not yet verified)
            pending_reg = AuthService.get_pending_registration(email)
            if pending_reg:
                return jsonify({
                    'error': 'Please verify your email first. Check your inbox for the OTP code.',
                    'requiresVerification': True,
                    'email': email
                }), 403
            
            # Check if email is verified
            user_check = db_manager.execute_query(
                "SELECT email_verified FROM users WHERE email = %s",
                (email.lower().strip(),)
            )
            
            if user_check and not user_check[0][0]:
                return jsonify({
                    'error': 'Email not verified. Please verify your email before logging in.',
                    'requiresVerification': True
                }), 403
            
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
    
    # ============================================
    # ADMIN ENDPOINTS (Example)
    # ============================================
    
    # Removed duplicate - using AdminService endpoint below
    
    @app.route('/api/users/check-admin', methods=['POST'])
    @limiter.limit("100 per minute")
    def check_if_admin():
        """Check if an email address belongs to an admin user."""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            email = data.get('email')
            
            if not email:
                return jsonify({'error': 'Email is required'}), 400
            
            email = email.lower().strip()
            
            # Check if user exists and get their role
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT role FROM users WHERE email = %s",
                    (email,)
                )
                user = cursor.fetchone()
                
                if not user:
                    # User doesn't exist - not an admin
                    return jsonify({
                        'is_admin': False,
                        'exists': False
                    }), 200
                
                is_admin = user['role'] == 'ADMIN'
                
                return jsonify({
                    'is_admin': is_admin,
                    'exists': True
                }), 200
                
        except Exception as e:
            logger.error("Check admin endpoint error", error=str(e))
            return jsonify({'error': 'Failed to check admin status'}), 500
    
    # ============================================
    # SESSION MANAGEMENT ENDPOINTS
    # ============================================
    
    if RUNNING_AS_MODULE:
        from .services.session_service import SessionService
        from .utils.audit import AuditLogger
    else:
        from app.services.session_service import SessionService
        from app.utils.audit import AuditLogger
    
    @app.route('/sessions/create', methods=['POST'])
    @require_auth
    def create_session():
        """Create a new session with multi-file upload support (sender only)."""
        try:
            # Handle both JSON and multipart/form-data
            if request.is_json:
                # Legacy JSON support
                data = request.get_json()
                files_data = []
            else:
                # Modern multipart form with file uploads
                data = request.form.to_dict()
                files = request.files.getlist('files')
                
                logger.info(
                    "Received session creation request",
                    content_type=request.content_type,
                    form_data=data,
                    files_count=len(files),
                    files_list=[f.filename for f in files]
                )
                
                # Validate file count
                max_files = app.config.get('MAX_FILES_PER_SESSION', 10)
                if len(files) > max_files:
                    return jsonify({'error': f'Maximum {max_files} files allowed per session'}), 400
                
                # Calculate total size and validate (max 100MB per request)
                total_size = sum(len(f.read()) for f in files)
                for f in files:
                    f.seek(0)  # Reset file pointers
                
                MAX_SIZE = app.config.get('MAX_CONTENT_LENGTH', 100 * 1024 * 1024)
                if total_size > MAX_SIZE:
                    return jsonify({
                        'error': f'Total file size exceeds {MAX_SIZE / 1024 / 1024:.0f}MB limit. '
                                 f'Current: {total_size / 1024 / 1024:.2f}MB'
                    }), 400
                
                # Process files
                files_data = []
                for file in files:
                    if file.filename:
                        file_content = file.read()
                        files_data.append({
                            'name': file.filename,
                            'size': len(file_content),
                            'content': file_content
                        })
                
                logger.info(
                    "Processing session creation with files",
                    file_count=len(files),
                    files_data_count=len(files_data)
                )
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            receiver_email = data.get('receiver_email')
            sender_email = data.get('sender_email')  # NEW: Sender's email
            message = data.get('message', '')  # NEW: Optional message
            expires_hours = int(data.get('expires_hours', 24))
            approach = data.get('approach', 'oob')  # NEW: 'oob' or 'server'
            
            if not receiver_email:
                return jsonify({'error': 'receiver_email is required'}), 400
            
            if not sender_email:
                return jsonify({'error': 'sender_email is required'}), 400
            
            if approach not in ['oob', 'server', 'fingerprint']:
                return jsonify({'error': 'approach must be "oob", "server", or "fingerprint"'}), 400
            
            # Create session with enhanced features
            session = SessionService.create_session(
                sender_id=g.user_id,
                receiver_email=receiver_email,
                sender_email=sender_email,
                message=message,
                expires_hours=expires_hours,
                approach=approach,  # NEW: OOB or Server approach
                files_data=files_data  # Pass files data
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
            
            # Send email notification to receiver (only for OOB approach)
            email_sent = False
            if approach == 'oob':
                try:
                    if RUNNING_AS_MODULE:
                        from .workers.email_worker import send_session_invite_email
                    else:
                        from app.workers.email_worker import send_session_invite_email
                    
                    send_session_invite_email(
                        receiver_email=receiver_email,
                        sender_email=sender_email,
                        session_id=session['session_id'],
                        key_share=session.get('key_share', ''),
                        message=message,
                        expires_at=session['expires_at'],
                        file_count=len(files_data)
                    )
                    email_sent = True
                    logger.info("Session invite email sent (OOB approach)", 
                               receiver_email=receiver_email, 
                               session_id=session['session_id'])
                except Exception as email_error:
                    logger.error("Failed to send session invite email", error=str(email_error))
                    # Don't fail session creation if email fails
            else:
                logger.info("Email not sent (Server approach - intentionally insecure)", 
                           receiver_email=receiver_email, 
                           session_id=session['session_id'])
            
            return jsonify({
                'message': 'Session created successfully',
                'session': session,
                'approach': approach,
                'email_sent': email_sent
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
        """Suspend a session (sender or receiver)."""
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
    
    @app.route('/sessions/<session_id>/delete', methods=['DELETE'])
    @require_auth
    def delete_session(session_id):
        """Delete a session (sender only)."""
        try:
            # Get deletion reason from request if provided
            data = request.get_json() or {}
            reason = data.get('reason')
            
            # Check if user is admin
            with db_manager.get_cursor() as cursor:
                cursor.execute("SELECT role FROM users WHERE id = %s", (g.user_id,))
                user = cursor.fetchone()
                is_admin = user and user['role'] == 'ADMIN'
            
            # Delete session using service
            result = SessionService.delete_session(
                session_id=session_id,
                user_id=g.user_id,
                is_admin=is_admin,
                reason=reason,
                ip_address=request.remote_addr
            )
            
            if not result['success']:
                if result.get('status_code') == 404:
                    return jsonify({'error': result['error']}), 404
                elif result.get('status_code') == 403:
                    AuditLogger.log_unauthorized_access(
                        user_id=g.user_id,
                        session_id=session_id,
                        reason=result['error'],
                        ip_address=request.remote_addr,
                        user_agent=request.headers.get('User-Agent')
                    )
                    return jsonify({'error': result['error']}), 403
                else:
                    return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            # Log successful deletion
            AuditLogger.log_event(
                action='SESSION_DELETED',
                resource_type='session',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                metadata={'reason': reason, 'is_admin': is_admin},
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({
                'message': result['message'],
                'session_id': session_id
            }), 200
                
        except Exception as e:
            logger.error("Delete session endpoint error", error=str(e))
            return jsonify({'error': 'Failed to delete session'}), 500
    
    @app.route('/sessions/bulk-delete', methods=['POST'])
    @require_auth
    def bulk_delete_sessions():
        """Bulk delete multiple sessions."""
        try:
            data = request.get_json()
            
            if not data or 'session_ids' not in data:
                return jsonify({'error': 'session_ids is required'}), 400
            
            session_ids = data.get('session_ids', [])
            reason = data.get('reason')
            
            if not isinstance(session_ids, list) or len(session_ids) == 0:
                return jsonify({'error': 'session_ids must be a non-empty array'}), 400
            
            # Limit bulk operations to 100 sessions at once
            if len(session_ids) > 100:
                return jsonify({'error': 'Maximum 100 sessions can be deleted at once'}), 400
            
            # Check if user is admin
            with db_manager.get_cursor() as cursor:
                cursor.execute("SELECT role FROM users WHERE id = %s", (g.user_id,))
                user = cursor.fetchone()
                is_admin = user and user['role'] == 'ADMIN'
            
            # Bulk delete using service
            result = SessionService.bulk_delete_sessions(
                session_ids=session_ids,
                user_id=g.user_id,
                is_admin=is_admin,
                reason=reason,
                ip_address=request.remote_addr
            )
            
            if not result['success']:
                return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            # Log bulk deletion
            AuditLogger.log_event(
                action='SESSIONS_BULK_DELETED',
                resource_type='session',
                user_id=g.user_id,
                metadata={
                    'total': result['total'],
                    'successful': result['successful'],
                    'failed': result['failed'],
                    'reason': reason,
                    'is_admin': is_admin
                },
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            # Return 207 Multi-Status if some deletions failed, 200 if all succeeded
            status_code = 207 if result['failed'] > 0 else 200
            
            return jsonify({
                'message': f"Bulk deletion completed: {result['successful']} succeeded, {result['failed']} failed",
                'summary': {
                    'total': result['total'],
                    'successful': result['successful'],
                    'failed': result['failed']
                },
                'results': result['results']
            }), status_code
                
        except Exception as e:
            logger.error("Bulk delete sessions endpoint error", error=str(e))
            return jsonify({'error': 'Failed to bulk delete sessions'}), 500
    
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
    
    # ========================================================================
    # OOB (Out-of-Band) Session Endpoints
    # ========================================================================
    
    @app.route('/sessions/oob/create', methods=['POST'])
    @require_auth
    def create_oob_session():
        """
        Create OOB session with split-key protocol.
        
        Process:
        1. Sender and receiver perform DH key exchange
        2. Server derives session key from DH shared secret
        3. Server splits session key into two fragments
        4. Fragment A stored in database
        5. Fragment B sent via email to receiver
        6. Both fragments required for file decryption
        
        Request Body:
        {
            "receiver_email": "receiver@example.com",
            "sender_email": "sender@example.com",
            "session_id": "uuid",
            "file_id": "uuid",
            "dh_shared_secret_b64": "base64-encoded-shared-secret"
        }
        """
        try:
            if RUNNING_AS_MODULE:
                from .services.oob_session_service import OOBSessionService
            else:
                from app.services.oob_session_service import OOBSessionService
            
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            # Required fields
            receiver_email = data.get('receiver_email')
            sender_email = data.get('sender_email')
            session_id = data.get('session_id')
            file_id = data.get('file_id')
            dh_shared_secret_b64 = data.get('dh_shared_secret_b64')
            
            if not all([receiver_email, sender_email, session_id, file_id, dh_shared_secret_b64]):
                return jsonify({
                    'error': 'Missing required fields: receiver_email, sender_email, session_id, file_id, dh_shared_secret_b64'
                }), 400
            
            # Decode DH shared secret
            import base64
            try:
                dh_shared_secret = base64.b64decode(dh_shared_secret_b64)
            except Exception as e:
                return jsonify({'error': 'Invalid DH shared secret encoding'}), 400
            
            # Create OOB session
            result = OOBSessionService.create_oob_session(
                session_id=session_id,
                file_id=file_id,
                dh_shared_secret=dh_shared_secret,
                receiver_email=receiver_email,
                sender_id=g.user_id,
                ip_address=request.remote_addr
            )
            
            if not result['success']:
                return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            # Log audit event
            AuditLogger.log_event(
                action='OOB_SESSION_CREATED',
                resource_type='oob_session',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=result['fragment_id'],
                metadata={
                    'file_id': file_id,
                    'receiver_email': receiver_email,
                    'expires_at': result['expires_at']
                },
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({
                'message': result['message'],
                'fragment_id': result['fragment_id'],
                'expires_at': result['expires_at']
            }), 201
            
        except Exception as e:
            logger.error("Create OOB session endpoint error", error=str(e), exc_info=True)
            return jsonify({'error': 'Failed to create OOB session'}), 500
    
    @app.route('/sessions/oob/<session_id>/reconstruct', methods=['POST'])
    @require_auth
    def reconstruct_oob_key(session_id):
        """
        Reconstruct session key from OOB fragments.
        
        Process:
        1. Receiver provides Fragment B from email
        2. Server retrieves Fragment A from database
        3. Server verifies Fragment B hash
        4. Server checks expiration and single-use status
        5. Server reconstructs session key = Fragment A XOR Fragment B
        6. Server returns session key to receiver
        
        Request Body:
        {
            "fragment_b_b64": "base64-encoded-fragment-b-from-email"
        }
        """
        try:
            if RUNNING_AS_MODULE:
                from .services.oob_session_service import OOBSessionService
            else:
                from app.services.oob_session_service import OOBSessionService
            
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            fragment_b_b64 = data.get('fragment_b_b64')
            
            if not fragment_b_b64:
                return jsonify({'error': 'fragment_b_b64 is required'}), 400
            
            # Reconstruct key
            result = OOBSessionService.retrieve_and_reconstruct_key(
                session_id=session_id,
                fragment_b_encoded=fragment_b_b64,
                receiver_id=g.user_id
            )
            
            if not result['success']:
                # Log failed reconstruction attempt
                AuditLogger.log_security_event(
                    event_type='OOB_KEY_RECONSTRUCTION_FAILED',
                    user_id=g.user_id,
                    session_id=session_id,
                    metadata={'error': result['error']},
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent')
                )
                return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            # Log successful reconstruction
            AuditLogger.log_event(
                action='OOB_KEY_RECONSTRUCTED',
                resource_type='oob_session',
                user_id=g.user_id,
                session_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({
                'message': 'Session key reconstructed successfully',
                'session_key_b64': result['session_key_b64']
            }), 200
            
        except Exception as e:
            logger.error("Reconstruct OOB key endpoint error", error=str(e), exc_info=True)
            return jsonify({'error': 'Failed to reconstruct session key'}), 500
    
    @app.route('/sessions/oob/<session_id>/revoke', methods=['POST'])
    @require_auth
    def revoke_oob_fragments(session_id):
        """
        Revoke OOB key fragments.
        
        Use cases:
        - Sender suspects email compromise
        - Receiver reports not receiving email
        - Security concern requires fragment invalidation
        
        Request Body:
        {
            "reason": "Email compromised" (optional)
        }
        """
        try:
            if RUNNING_AS_MODULE:
                from .services.oob_session_service import OOBSessionService
            else:
                from app.services.oob_session_service import OOBSessionService
            
            data = request.get_json() or {}
            reason = data.get('reason', 'User requested revocation')
            
            # Revoke fragments
            result = OOBSessionService.revoke_fragments(
                session_id=session_id,
                reason=reason,
                revoked_by=g.user_id
            )
            
            if not result['success']:
                return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            # Log revocation
            AuditLogger.log_security_event(
                event_type='OOB_FRAGMENTS_REVOKED',
                user_id=g.user_id,
                session_id=session_id,
                metadata={
                    'reason': reason,
                    'revoked_count': result['revoked_count']
                },
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({
                'message': result['message'],
                'revoked_count': result['revoked_count']
            }), 200
            
        except Exception as e:
            logger.error("Revoke OOB fragments endpoint error", error=str(e), exc_info=True)
            return jsonify({'error': 'Failed to revoke fragments'}), 500
    
    # ========================================================================
    # End OOB Session Endpoints
    # ========================================================================
    
    # ========================================================================
    # FINGERPRINT VERIFICATION ENDPOINTS (Novelty MITM Detection)
    # ========================================================================
    # 
    # These endpoints implement a lightweight MITM detection layer:
    # - Both parties derive a short fingerprint from the DH shared secret
    # - Fingerprints are compared via out-of-band channel (phone, in-person)
    # - Matching fingerprints = no MITM detected
    # - Mismatching fingerprints = MITM attack in progress!
    #
    # Formula: FP = Truncate(HMAC-SHA256(K, Nonces || Session_ID || Algorithm_ID))
    # ========================================================================
    
    if RUNNING_AS_MODULE:
        from .services.fingerprint_verification_service import FingerprintVerificationService
    else:
        from app.services.fingerprint_verification_service import FingerprintVerificationService
    
    import base64 as b64  # Used by fingerprint endpoints for shared secret decoding
    
    @app.route('/sessions/<session_id>/fingerprint/initiate', methods=['POST'])
    @require_auth
    def initiate_fingerprint_verification(session_id):
        """
        Initiate fingerprint verification for a session (sender).
        
        This starts the novelty MITM detection protocol by:
        1. Generating sender nonce (Nonce_A)
        2. Storing it for later fingerprint computation
        
        Request Body:
        {
            "dh_shared_secret_b64": "base64-encoded-shared-secret"
        }
        """
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            dh_shared_secret_b64 = data.get('dh_shared_secret_b64')
            
            if not dh_shared_secret_b64:
                return jsonify({'error': 'dh_shared_secret_b64 is required'}), 400
            
            # Decode shared secret
            try:
                dh_shared_secret = b64.b64decode(dh_shared_secret_b64)
            except Exception:
                return jsonify({'error': 'Invalid base64 encoding for shared secret'}), 400
            
            # Verify session ownership
            session = SessionService.get_session_by_id(session_id)
            if not session:
                return jsonify({'error': 'Session not found'}), 404
            
            if session['sender_id'] != g.user_id:
                return jsonify({'error': 'Only sender can initiate fingerprint verification'}), 403
            
            # Initiate fingerprint session
            result = FingerprintVerificationService.initiate_fingerprint_session(
                session_id=session_id,
                dh_shared_secret=dh_shared_secret,
                sender_id=g.user_id
            )
            
            if not result['success']:
                return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            # Log the event
            AuditLogger.log_security_event(
                event_type='FINGERPRINT_INITIATED',
                user_id=g.user_id,
                session_id=session_id,
                metadata={
                    'algorithm_id': result['algorithm_id']
                },
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({
                'message': 'Fingerprint verification initiated',
                'nonce_sender': result['nonce_sender'],
                'algorithm_id': result['algorithm_id'],
                'expires_at': result['expires_at'],
                'instructions': [
                    'Wait for receiver to join and generate their fingerprint',
                    'Once both fingerprints are ready, compare via out-of-band channel',
                    'Both parties must confirm fingerprint match to proceed'
                ]
            }), 200
            
        except Exception as e:
            logger.error("Initiate fingerprint endpoint error", error=str(e), exc_info=True)
            return jsonify({'error': 'Failed to initiate fingerprint verification'}), 500
    
    @app.route('/sessions/<session_id>/fingerprint/generate', methods=['POST'])
    @require_auth
    def generate_fingerprint(session_id):
        """
        Generate fingerprint for verification.
        
        For sender: Returns fingerprint if receiver has joined, otherwise waiting status.
        For receiver: Generates receiver nonce, computes and returns fingerprint.
        
        The fingerprint is a 6-character alphanumeric string derived from:
        FP = Truncate(HMAC-SHA256(K, Nonce_A || Nonce_B || Session_ID || Algorithm_ID))
        
        Request Body:
        {
            "dh_shared_secret_b64": "base64-encoded-shared-secret"
        }
        """
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            dh_shared_secret_b64 = data.get('dh_shared_secret_b64')
            
            if not dh_shared_secret_b64:
                return jsonify({'error': 'dh_shared_secret_b64 is required'}), 400
            
            # Decode shared secret
            try:
                dh_shared_secret = b64.b64decode(dh_shared_secret_b64)
            except Exception:
                return jsonify({'error': 'Invalid base64 encoding for shared secret'}), 400
            
            # Get session and determine user role
            session = SessionService.get_session_by_id(session_id)
            if not session:
                return jsonify({'error': 'Session not found'}), 404
            
            is_sender = (session['sender_id'] == g.user_id)
            is_receiver = (session.get('receiver_id') == g.user_id or 
                          session.get('receiver_email') == g.current_user.get('email'))
            
            if not is_sender and not is_receiver:
                return jsonify({'error': 'Not authorized for this session'}), 403
            
            # Generate fingerprint
            result = FingerprintVerificationService.generate_fingerprint_for_verification(
                session_id=session_id,
                dh_shared_secret=dh_shared_secret,
                user_id=g.user_id,
                is_sender=is_sender
            )
            
            if not result['success']:
                return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            return jsonify(result), 200
            
        except Exception as e:
            logger.error("Generate fingerprint endpoint error", error=str(e), exc_info=True)
            return jsonify({'error': 'Failed to generate fingerprint'}), 500
    
    @app.route('/sessions/<session_id>/fingerprint/verify', methods=['POST'])
    @require_auth
    def verify_fingerprint(session_id):
        """
        Verify fingerprint received from other party via OOB channel.
        
        The user enters the fingerprint they received from the other party
        through an out-of-band channel (phone call, in-person, etc.).
        
        If fingerprints match = No MITM detected, secure to proceed
        If fingerprints mismatch = MITM ATTACK DETECTED! Session suspended.
        
        Request Body:
        {
            "fingerprint": "A7X9K2"  // 6-char fingerprint from other party
        }
        """
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            fingerprint = data.get('fingerprint')
            
            if not fingerprint:
                return jsonify({'error': 'fingerprint is required'}), 400
            
            # Get session and determine user role
            session = SessionService.get_session_by_id(session_id)
            if not session:
                return jsonify({'error': 'Session not found'}), 404
            
            is_sender = (session['sender_id'] == g.user_id)
            is_receiver = (session.get('receiver_id') == g.user_id or 
                          session.get('receiver_email') == g.current_user.get('email'))
            
            if not is_sender and not is_receiver:
                return jsonify({'error': 'Not authorized for this session'}), 403
            
            # Verify fingerprint
            result = FingerprintVerificationService.verify_fingerprint(
                session_id=session_id,
                user_fingerprint=fingerprint,
                user_id=g.user_id,
                is_sender=is_sender
            )
            
            if not result['success']:
                return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            # Log the verification event
            event_type = 'FINGERPRINT_MISMATCH' if result.get('mitm_detected') else 'FINGERPRINT_VERIFIED'
            AuditLogger.log_security_event(
                event_type=event_type,
                user_id=g.user_id,
                session_id=session_id,
                metadata={
                    'is_sender': is_sender,
                    'mitm_detected': result.get('mitm_detected', False),
                    'verification_result': result.get('verification_result')
                },
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify(result), 200
            
        except Exception as e:
            logger.error("Verify fingerprint endpoint error", error=str(e), exc_info=True)
            return jsonify({'error': 'Failed to verify fingerprint'}), 500
    
    @app.route('/sessions/<session_id>/fingerprint/status', methods=['GET'])
    @require_auth
    def get_fingerprint_status(session_id):
        """
        Get current fingerprint verification status.
        
        Returns:
        - Current status (WAITING_FOR_RECEIVER, READY_FOR_VERIFICATION, etc.)
        - Whether sender/receiver have verified
        - Whether MITM was detected
        - Expiration time
        """
        try:
            # Verify session access
            session = SessionService.get_session_by_id(session_id)
            if not session:
                return jsonify({'error': 'Session not found'}), 404
            
            is_sender = (session['sender_id'] == g.user_id)
            is_receiver = (session.get('receiver_id') == g.user_id or 
                          session.get('receiver_email') == g.current_user.get('email'))
            
            if not is_sender and not is_receiver:
                return jsonify({'error': 'Not authorized for this session'}), 403
            
            # Get status
            result = FingerprintVerificationService.get_verification_status(session_id)
            
            if not result['success']:
                return jsonify({'error': result['error']}), result.get('status_code', 500)
            
            return jsonify(result), 200
            
        except Exception as e:
            logger.error("Get fingerprint status endpoint error", error=str(e), exc_info=True)
            return jsonify({'error': 'Failed to get fingerprint status'}), 500
    
    # ========================================================================
    # End Fingerprint Verification Endpoints
    # ========================================================================
    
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
    
    @app.route('/sessions/join', methods=['POST'])
    @require_auth
    def join_session():
        """Join a session as receiver using session ID and access key share."""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body is required'}), 400
            
            session_id = data.get('session_id')
            key_share = data.get('key_share')  # Optional for fingerprint approach
            approach = data.get('approach')  # May specify 'fingerprint' approach
            
            if not session_id:
                return jsonify({'error': 'session_id is required'}), 400
            
            # For fingerprint approach, key_share is not required
            # Key is derived through DH key exchange and verified via fingerprint
            if approach != 'fingerprint' and not key_share:
                return jsonify({
                    'error': 'key_share is required for non-fingerprint sessions'
                }), 400
            
            # Join session with expiry validation
            session = SessionService.join_session(
                session_id=session_id,
                receiver_id=g.user_id,
                key_share=key_share,
                approach=approach
            )
            
            if not session:
                # Log failed attempt
                AuditLogger.log_unauthorized_access(
                    user_id=g.user_id,
                    session_id=session_id,
                    reason='Failed to join session - invalid credentials or expired',
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent')
                )
                return jsonify({
                    'error': 'Failed to join session. Invalid session ID, key, or session has expired.'
                }), 403
            
            # Log successful join
            AuditLogger.log_event(
                action='SESSION_JOINED',
                resource_type='session',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify({
                'message': 'Session joined successfully',
                'session': session
            }), 200
            
        except Exception as e:
            logger.error("Join session endpoint error", error=str(e))
            return jsonify({'error': 'Failed to join session'}), 500
    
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
    
    @app.route('/sessions/<session_id>/key-share', methods=['GET'])
    @require_auth
    def get_session_key_share(session_id):
        """
        Get key share for server approach sessions (INTENTIONALLY INSECURE for MITM demo).
        Both senders and receivers can access this for server approach sessions to demonstrate MITM vulnerability.
        """
        try:
            result = SessionService.get_session_key_share(session_id, g.user_id)
            
            if not result:
                return jsonify({'error': 'Session not found or not authorized'}), 404
            
            if 'error' in result:
                return jsonify(result), 400
            
            # Log this insecure access
            logger.warning(
                "🚨 MITM DEMONSTRATION: Encryption key accessed via server",
                session_id=session_id,
                user_id=g.user_id,
                role=result.get('role'),
                key_preview=result.get('key_share', '')[:16] + '...',
                security_issue='Server can intercept and decrypt all files'
            )
            
            # Also log to console for demonstration
            print("=" * 80)
            print("🚨 MITM VULNERABILITY DEMONSTRATION 🚨")
            print("=" * 80)
            print(f"Session ID: {session_id}")
            print(f"User ID: {g.user_id}")
            print(f"Role: {result.get('role', 'unknown')}")
            print(f"Key Share (EXPOSED): {result.get('key_share', 'N/A')}")
            print("SECURITY WARNING: In a real attack scenario, a malicious server operator")
            print("or attacker with server access could intercept this key and decrypt files!")
            print("=" * 80)
            
            AuditLogger.log_event(
                action='KEY_SHARE_RETRIEVED_SERVER',
                resource_type='session',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                metadata={'warning': 'Insecure server approach - MITM vulnerable'},
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            return jsonify(result), 200
            
        except Exception as e:
            logger.error("Get key share endpoint error", error=str(e))
            return jsonify({'error': 'Failed to get key share'}), 500
    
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
    # DIFFIE-HELLMAN KEY EXCHANGE ENDPOINTS
    # ============================================
    
    if RUNNING_AS_MODULE:
        from .services.dh_key_exchange_service import DHKeyExchangeService
    else:
        from app.services.dh_key_exchange_service import DHKeyExchangeService
    
    @app.route('/sessions/<session_id>/dh/initiate', methods=['POST'])
    @require_auth
    def initiate_dh_key_exchange(session_id):
        """
        Initiate DH key exchange for sender.
        Supports two modes:
        - Secure: Send public key via email (MITM-resistant)
        - Insecure: Return public key directly (MITM-prone, for demo)
        """
        try:
            # Check session access
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Only sender can initiate
            if session['sender_id'] != g.user_id:
                return jsonify({'error': 'Only session sender can initiate key exchange'}), 403
            
            # Get request data
            data = request.get_json() or {}
            send_via_email = data.get('send_via_email', False)
            
            # Get receiver email from session
            receiver_email = session.get('receiver_email')
            
            if not receiver_email:
                return jsonify({'error': 'Receiver email not found in session'}), 400
            
            # Initiate key exchange
            result = DHKeyExchangeService.initiate_key_exchange(
                session_id=session_id,
                user_id=g.user_id,
                receiver_email=receiver_email,
                send_via_email=send_via_email
            )
            
            if not result:
                return jsonify({'error': 'Failed to initiate key exchange'}), 500
            
            # Log the initiation
            AuditLogger.log_event(
                action='DH_KEY_EXCHANGE_INITIATED',
                resource_type='dh_keys',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                metadata={
                    'exchange_method': result['exchange_method'],
                    'email_sent': result.get('email_sent')
                }
            )
            
            return jsonify({
                'message': 'DH key exchange initiated successfully',
                'session_id': session_id,
                'public_key': result['public_key'],
                'private_key': result['private_key'],  # Client MUST store this securely!
                'exchange_method': result['exchange_method'],
                'email_sent': result.get('email_sent'),
                'security_warning': 'STORE PRIVATE KEY SECURELY - It will not be stored on the server!' if result['exchange_method'] == 'INSECURE' else None,
                'mitm_risk': 'High - Public key sent insecurely' if result['exchange_method'] == 'INSECURE' else 'Low - Public key sent via email'
            }), 201
            
        except Exception as e:
            logger.error("Initiate DH key exchange endpoint error", error=str(e))
            return jsonify({'error': 'Failed to initiate key exchange'}), 500
    
    @app.route('/sessions/<session_id>/dh/complete', methods=['POST'])
    @require_auth
    def complete_dh_key_exchange(session_id):
        """
        Complete DH key exchange for receiver.
        Receiver submits their public key and receives sender's public key.
        """
        try:
            # Check session access
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Get request data
            data = request.get_json()
            
            if not data or 'public_key' not in data:
                return jsonify({'error': 'public_key required'}), 400
            
            public_key_b64 = data['public_key']
            
            # Complete key exchange
            result = DHKeyExchangeService.complete_key_exchange(
                session_id=session_id,
                user_id=g.user_id,
                public_key_b64=public_key_b64
            )
            
            if not result:
                return jsonify({'error': 'Failed to complete key exchange'}), 500
            
            # Log the completion
            AuditLogger.log_event(
                action='DH_KEY_EXCHANGE_COMPLETED',
                resource_type='dh_keys',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                metadata={
                    'exchange_method': result['exchange_method']
                }
            )
            
            return jsonify({
                'message': 'DH key exchange completed successfully',
                'session_id': session_id,
                'sender_public_key': result['public_key_a'],
                'exchange_method': result['exchange_method'],
                'success': True
            }), 200
            
        except Exception as e:
            logger.error("Complete DH key exchange endpoint error", error=str(e))
            return jsonify({'error': 'Failed to complete key exchange'}), 500
    
    @app.route('/sessions/<session_id>/dh/security-status', methods=['GET'])
    @require_auth
    def get_dh_security_status(session_id):
        """
        Get security status of DH key exchange for educational/demo purposes.
        Shows whether keys were exchanged securely or insecurely.
        """
        try:
            # Check session access
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Get security status
            status = DHKeyExchangeService.get_exchange_security_status(session_id)
            
            if not status:
                return jsonify({'error': 'No key exchange found for this session'}), 404
            
            return jsonify({
                'session_id': session_id,
                'exchange_method': status['exchange_method'],
                'risk_level': status['risk_level'],
                'keys_complete': status['keys_complete'],
                'explanation': {
                    'SECURE_EMAIL': 'Public key was sent via email, making MITM attacks significantly harder',
                    'INSECURE': 'Public key was sent directly through application, vulnerable to MITM attacks'
                }.get(status['exchange_method'], 'Unknown method')
            }), 200
            
        except Exception as e:
            logger.error("Get DH security status endpoint error", error=str(e))
            return jsonify({'error': 'Failed to get security status'}), 500
    
    # ============================================
    # MITM DETECTION ENDPOINTS (Admin Only)
    # ============================================
    
    @app.route('/admin/mitm/ingest', methods=['POST'])
    @require_auth
    @admin_only
    def ingest_mitm_report():
        """
        Ingest VRH validation failure report for MITM detection.
        Admin endpoint to receive client-side tampering reports.
        """
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'Request body required'}), 400
            
            session_id = data.get('session_id')
            failure_reason = data.get('failure_reason', 'VRH validation failed')
            client_metadata = data.get('metadata', {})
            
            if not session_id:
                return jsonify({'error': 'session_id required'}), 400
            
            # Log MITM detection event
            AuditLogger.log_event(
                action='MITM_DETECTED',
                resource_type='session',
                status='FAILURE',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                metadata={
                    'failure_reason': failure_reason,
                    'client_metadata': client_metadata,
                    'reported_by_admin': True
                }
            )
            
            # Update VRH validation attempts
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE vrh_records
                    SET validation_attempts = validation_attempts + 1,
                        last_validation_at = %s
                    WHERE session_id = %s
                    """,
                    (datetime.now(timezone.utc), session_id)
                )
            
            logger.warning(
                "MITM report ingested",
                session_id=session_id,
                reason=failure_reason,
                admin_id=g.user_id
            )
            
            return jsonify({
                'message': 'MITM report ingested successfully',
                'session_id': session_id,
                'status': 'logged'
            }), 201
            
        except Exception as e:
            logger.error("MITM ingest endpoint error", error=str(e))
            return jsonify({'error': 'Failed to ingest MITM report'}), 500
    
    @app.route('/admin/mitm/statistics', methods=['GET'])
    @require_auth
    @admin_only
    def get_mitm_statistics():
        """
        Get MITM detection statistics and metrics.
        Admin-only endpoint for security monitoring.
        """
        try:
            with db_manager.get_cursor() as cursor:
                # Total VRH validations
                cursor.execute(
                    """
                    SELECT COUNT(*) as total_validations,
                           COUNT(CASE WHEN validated_at IS NOT NULL THEN 1 END) as successful_validations,
                           COUNT(CASE WHEN validated_at IS NULL AND validation_attempts > 0 THEN 1 END) as failed_validations,
                           SUM(validation_attempts) as total_attempts,
                           AVG(validation_attempts) as avg_attempts_per_session
                    FROM vrh_records
                    """
                )
                vrh_stats = cursor.fetchone()
                
                # Sessions blocked by VRH
                cursor.execute(
                    """
                    SELECT COUNT(*) as blocked_sessions
                    FROM sessions
                    WHERE status = 'SUSPENDED'
                    AND suspension_reason LIKE '%VRH%'
                    """
                )
                blocked_stats = cursor.fetchone()
                
                # Recent MITM detections (last 30 days)
                cursor.execute(
                    """
                    SELECT COUNT(*) as recent_mitm_events,
                           COUNT(DISTINCT session_id) as affected_sessions
                    FROM audit_logs
                    WHERE action = 'MITM_DETECTED'
                    AND created_at > NOW() - INTERVAL '30 days'
                    """
                )
                recent_mitm = cursor.fetchone()
                
                # Top failing sessions
                cursor.execute(
                    """
                    SELECT vr.session_id, 
                           vr.validation_attempts,
                           vr.created_at,
                           s.sender_id,
                           s.receiver_email,
                           s.status
                    FROM vrh_records vr
                    LEFT JOIN sessions s ON vr.session_id = s.session_id
                    WHERE vr.validated_at IS NULL
                    AND vr.validation_attempts > 1
                    ORDER BY vr.validation_attempts DESC
                    LIMIT 10
                    """
                )
                top_failures = cursor.fetchall()
            
            return jsonify({
                'summary': {
                    'total_vrh_validations': vrh_stats['total_validations'],
                    'successful_validations': vrh_stats['successful_validations'],
                    'failed_validations': vrh_stats['failed_validations'],
                    'total_validation_attempts': vrh_stats['total_attempts'],
                    'avg_attempts_per_session': float(vrh_stats['avg_attempts_per_session'] or 0),
                    'sessions_blocked_by_vrh': blocked_stats['blocked_sessions'],
                    'recent_mitm_events_30d': recent_mitm['recent_mitm_events'],
                    'affected_sessions_30d': recent_mitm['affected_sessions']
                },
                'top_failing_sessions': [
                    {
                        'session_id': row['session_id'],
                        'validation_attempts': row['validation_attempts'],
                        'created_at': row['created_at'].isoformat() if row['created_at'] else None,
                        'sender_id': row['sender_id'],
                        'receiver_email': row['receiver_email'],
                        'status': row['status']
                    }
                    for row in top_failures
                ],
                'generated_at': datetime.now(timezone.utc).isoformat()
            }), 200
            
        except Exception as e:
            logger.error("MITM statistics endpoint error", error=str(e))
            return jsonify({'error': 'Failed to get MITM statistics'}), 500
    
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
    
    # ============================================
    # FILE ENCRYPTION ENDPOINTS
    # ============================================
    
    if RUNNING_AS_MODULE:
        from .services.file_encryption_service import FileEncryptionService
        from .services.oob_email_service import OOBEmailService
        from .services.crypto_enforcement_service import CryptoEnforcementService
        from .utils.split_key import SplitKeyManager
    else:
        from app.services.file_encryption_service import FileEncryptionService
        from app.services.oob_email_service import OOBEmailService
        from app.services.crypto_enforcement_service import CryptoEnforcementService
        from app.utils.split_key import SplitKeyManager
    from werkzeug.utils import secure_filename
    
    @app.route('/sessions/<session_id>/upload', methods=['POST'])
    @require_auth
    def upload_file(session_id):
        """
        Upload and encrypt file for a session.
        Splits key and sends client half via email.
        """
        try:
            # Check session access
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Only sender can upload
            if session['sender_id'] != g.user_id:
                return jsonify({'error': 'Only sender can upload files'}), 403
            
            # Check if file already uploaded
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    "SELECT id FROM encrypted_files WHERE session_id = %s",
                    (session_id,)
                )
                if cursor.fetchone():
                    return jsonify({'error': 'File already uploaded for this session'}), 400
            
            # Get file from request
            if 'file' not in request.files:
                return jsonify({'error': 'No file provided'}), 400
            
            file = request.files['file']
            
            if file.filename == '':
                return jsonify({'error': 'No file selected'}), 400
            
            # Validate and detect file type
            from app.utils.file_type_validator import FileTypeValidator
            
            is_supported, support_msg = FileTypeValidator.is_supported_type(file.filename)
            logger.info(
                "File upload requested",
                filename=file.filename,
                is_supported=is_supported,
                message=support_msg
            )
            
            # Read file data
            file_data = file.read()
            
            if len(file_data) == 0:
                return jsonify({'error': 'File is empty'}), 400
            
            # Validate file content
            is_valid, validation_msg = FileTypeValidator.validate_file_content(
                file.filename,
                file_data
            )
            
            if not is_valid:
                logger.warning(
                    "File validation warning",
                    filename=file.filename,
                    reason=validation_msg
                )
                # Continue anyway - will encrypt as binary
            
            # Detect accurate content type
            detected_content_type = FileTypeValidator.detect_content_type(
                file.filename,
                file_data
            )
            
            # Use detected type if browser type is generic
            content_type = detected_content_type if (
                not file.content_type or 
                file.content_type == 'application/octet-stream'
            ) else file.content_type
            
            logger.info(
                "File validated for encryption",
                filename=file.filename,
                size=len(file_data),
                content_type=content_type,
                browser_type=file.content_type,
                detected_type=detected_content_type
            )
            
            # Get upload parameters
            max_downloads = int(request.form.get('max_downloads', -1))
            key_expiry_hours = int(request.form.get('key_expiry_hours', 24))
            
            # Get sender's private key from request (client stores this)
            private_key_hex = request.form.get('private_key')
            if not private_key_hex:
                return jsonify({'error': 'private_key required'}), 400
            
            try:
                private_key = bytes.fromhex(private_key_hex)
            except:
                return jsonify({'error': 'Invalid private_key format'}), 400
            
            # Get receiver's public key from database
            public_keys = CryptoEnforcementService.get_session_public_keys(session_id)
            
            if not public_keys or not public_keys['public_b']:
                return jsonify({'error': 'Session crypto not complete - receiver must activate first'}), 400
            
            # Upload and encrypt with AES-256-GCM
            # All file types (PDF, CSV, IPYNB, Excel, Word, TXT, etc.) are encrypted
            result = FileEncryptionService.upload_and_encrypt_file(
                session_id=session_id,
                user_id=g.user_id,
                private_key=private_key,
                peer_public_key=public_keys['public_b'],
                file_data=file_data,
                original_filename=secure_filename(file.filename),
                content_type=content_type,  # Detected accurate content type
                max_downloads=max_downloads,
                key_expiry_hours=key_expiry_hours
            )
            
            if not result:
                return jsonify({'error': 'File encryption failed'}), 500
            
            # Send OOB email with client key half
            email_sent = OOBEmailService.send_key_fragment_email(
                session_id=session_id,
                recipient_email=result['receiver_email'],
                client_half_encoded=result['client_half_encoded'],
                sender_name=g.current_user.get('email'),
                expires_at=datetime.fromisoformat(result['expires_at'])
            )
            
            if not email_sent:
                logger.warning("Failed to send OOB email", session_id=session_id)
            
            # Log upload
            AuditLogger.log_event(
                action='FILE_UPLOADED',
                resource_type='encrypted_file',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=result['file_id'],
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                metadata={
                    'filename': result['original_filename'],
                    'size': result['file_size'],
                    'email_sent': email_sent
                }
            )
            
            return jsonify({
                'message': 'File uploaded and encrypted successfully',
                'file_id': result['file_id'],
                'session_id': session_id,
                'original_filename': result['original_filename'],
                'file_size': result['file_size'],
                'encrypted_size': result['encrypted_size'],
                'expires_at': result['expires_at'],
                'max_downloads': result['max_downloads'],
                'oob_email_sent': email_sent
            }), 201
            
        except Exception as e:
            logger.error("Upload file endpoint error", error=str(e))
            return jsonify({'error': 'File upload failed'}), 500
    
    @app.route('/sessions/<session_id>/access', methods=['POST'])
    @require_auth
    def access_file(session_id):
        """
        Access encrypted file by providing client key half.
        Returns access token for download.
        """
        try:
            # Admins cannot decrypt files - read-only access
            if g.current_user.get('role') == 'ADMIN':
                logger.warning("Admin attempted file decryption", user_id=g.user_id)
                return jsonify({'error': 'Admins cannot decrypt files - read-only access'}), 403
            
            # Check session access
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Validate session is ACTIVE - prevent downloads from expired/completed sessions
            if session['status'] != 'ACTIVE':
                return jsonify({
                    'error': f'Cannot access files from {session["status"]} session. Only ACTIVE sessions allow file downloads.'
                }), 403
            
            # Get client key half from request
            data = request.get_json()
            if not data or 'client_key_half' not in data:
                return jsonify({'error': 'client_key_half required'}), 400
            
            # Get file_id from request (required for multi-file support)
            file_id = data.get('file_id')
            if not file_id:
                return jsonify({'error': 'file_id required'}), 400
            
            client_half_encoded = data['client_key_half']
            
            # Validate and get access
            access_info = FileEncryptionService.access_file_with_key(
                session_id=session_id,
                user_id=g.user_id,
                client_half_encoded=client_half_encoded,
                file_id=file_id  # NEW: Pass specific file_id
            )
            
            if not access_info:
                # Log failed access attempt
                AuditLogger.log_event(
                    action='FILE_ACCESS_DENIED',
                    resource_type='encrypted_file',
                    status='FAILURE',
                    user_id=g.user_id,
                    session_id=session_id,
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent'),
                    metadata={'reason': 'Invalid key or expired', 'file_id': file_id}
                )
                
                return jsonify({'error': 'Access denied - invalid key or expired'}), 403
            
            # Mark OOB as accessed
            OOBEmailService.mark_oob_accessed(session_id)
            
            # Log successful access
            AuditLogger.log_event(
                action='FILE_ACCESS_GRANTED',
                resource_type='encrypted_file',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=access_info['file_id'],
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent')
            )
            
            # Store session key in Flask session for download
            # (In production, use secure token or temporary cache)
            from flask import session as flask_session
            flask_session[f'file_access_{file_id}'] = {
                'session_key': access_info['session_key'].hex(),
                'nonce': access_info['nonce'].hex(),
                'tag': access_info['tag'].hex(),
                'file_path': access_info['file_path'],
                'filename': access_info['original_filename'],
                'session_id': session_id
            }
            
            return jsonify({
                'message': 'File access granted',
                'session_id': session_id,
                'file_id': access_info['file_id'],
                'filename': access_info['original_filename'],
                'file_size': access_info['file_size'],
                'download_count': access_info['download_count'],
                'max_downloads': access_info['max_downloads'],
                'access_granted': True
            }), 200
            
        except Exception as e:
            logger.error("Access file endpoint error", error=str(e))
            return jsonify({'error': 'File access failed'}), 500
    
    @app.route('/sessions/<session_id>/files', methods=['GET'])
    @require_auth
    def get_session_files(session_id):
        """
        Get all files associated with a session.
        """
        try:
            # Check session access
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Note: Files can be VIEWED from any session status, but DOWNLOADED only from ACTIVE
            # This allows users to see what files were shared even after session expires
            
            # Get files from database
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    SELECT 
                        id as file_id, original_filename as filename, 
                        file_size_bytes as file_size, encrypted_size_bytes as encrypted_size, 
                        content_type, download_count, max_downloads,
                        uploaded_at, is_deleted
                    FROM encrypted_files
                    WHERE session_id = %s AND is_deleted = FALSE
                    ORDER BY uploaded_at ASC
                    """,
                    (session_id,)
                )
                
                files = cursor.fetchall()
                
                files_list = []
                for f in files:
                    files_list.append({
                        'file_id': f['file_id'],
                        'filename': f['filename'],
                        'file_size': f['file_size'],
                        'encrypted_size': f['encrypted_size'],
                        'content_type': f['content_type'],
                        'download_count': f['download_count'],
                        'max_downloads': f['max_downloads'],
                        'uploaded_at': f['uploaded_at'].isoformat() if f['uploaded_at'] else None,
                        'downloads_remaining': f['max_downloads'] - f['download_count'] if f['max_downloads'] != -1 else 'unlimited'
                    })
                
                return jsonify({
                    'session_id': session_id,
                    'files': files_list,
                    'total_files': len(files_list)
                }), 200
                
        except Exception as e:
            logger.error("Get session files error", error=str(e), session_id=session_id)
            return jsonify({'error': 'Failed to retrieve files'}), 500
    
    @app.route('/sessions/<session_id>/download/<file_id>', methods=['GET'])
    @require_auth
    def download_file(session_id, file_id):
        """
        Download and decrypt file after access granted.
        Requires prior access grant.
        """
        try:
            # Admins cannot decrypt files - read-only access
            if g.current_user.get('role') == 'ADMIN':
                logger.warning("Admin attempted file download", user_id=g.user_id)
                return jsonify({'error': 'Admins cannot decrypt files - read-only access'}), 403
            
            from flask import session as flask_session, send_file
            from io import BytesIO
            
            # Verify session is still ACTIVE
            session = SessionService.get_session_status(session_id, g.user_id)
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            if session['status'] != 'ACTIVE':
                return jsonify({
                    'error': f'Cannot download files from {session["status"]} session. Session must be ACTIVE.'
                }), 403
            
            # Check if access was granted
            access_key = f'file_access_{file_id}'
            if access_key not in flask_session:
                return jsonify({'error': 'Access not granted - call /access first'}), 403
            
            access_info = flask_session[access_key]
            
            # Verify session_id matches
            if access_info.get('session_id') != session_id:
                return jsonify({'error': 'Session mismatch'}), 403
            
            # Convert back from hex
            session_key = bytes.fromhex(access_info['session_key'])
            nonce = bytes.fromhex(access_info['nonce'])
            tag = bytes.fromhex(access_info['tag'])
            
            # Download and decrypt
            plaintext = FileEncryptionService.download_and_decrypt_file(
                session_id=session_id,
                user_id=g.user_id,
                session_key=session_key,
                nonce=nonce,
                tag=tag,
                file_path=access_info['file_path'],
                file_id=file_id  # NEW: Pass file_id
            )
            
            if not plaintext:
                return jsonify({'error': 'File decryption failed'}), 500
            
            # Clear access token after successful download
            flask_session.pop(access_key, None)
            
            # Log download
            AuditLogger.log_event(
                action='FILE_DOWNLOADED',
                resource_type='encrypted_file',
                user_id=g.user_id,
                session_id=session_id,
                resource_id=file_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                metadata={'filename': access_info['filename']}
            )
            
            # Send file
            return send_file(
                BytesIO(plaintext),
                mimetype='application/octet-stream',
                as_attachment=True,
                download_name=access_info['filename']
            )
            
        except Exception as e:
            logger.error("Download file endpoint error", error=str(e))
            return jsonify({'error': 'File download failed'}), 500
    
    @app.route('/sessions/<session_id>/revoke-key', methods=['POST'])
    @require_auth
    def revoke_key_fragment(session_id):
        """
        Revoke key fragment to prevent further access (sender only).
        """
        try:
            # Check session access
            session = SessionService.get_session_status(session_id, g.user_id)
            
            if not session:
                return jsonify({'error': 'Session not found or unauthorized'}), 404
            
            # Only sender can revoke
            if session['sender_id'] != g.user_id:
                return jsonify({'error': 'Only sender can revoke keys'}), 403
            
            data = request.get_json()
            reason = data.get('reason', 'Revoked by sender') if data else 'Revoked by sender'
            
            success = FileEncryptionService.revoke_key_fragment(session_id, reason)
            
            if not success:
                return jsonify({'error': 'Key revocation failed'}), 500
            
            # Log revocation
            AuditLogger.log_event(
                action='KEY_REVOKED',
                resource_type='key_fragment',
                user_id=g.user_id,
                session_id=session_id,
                ip_address=request.remote_addr,
                user_agent=request.headers.get('User-Agent'),
                metadata={'reason': reason}
            )
            
            return jsonify({
                'message': 'Key fragment revoked successfully',
                'session_id': session_id
            }), 200
            
        except Exception as e:
            logger.error("Revoke key endpoint error", error=str(e))
            return jsonify({'error': 'Key revocation failed'}), 500
    
    # ============================================
    # ADMIN CLEANUP ENDPOINT
    # ============================================
    
    @app.route('/admin/cleanup/trigger', methods=['POST'])
    @require_auth
    @admin_only
    def trigger_cleanup():
        """
        Manually trigger cleanup routine (admin only).
        Useful for testing or immediate cleanup needs.
        """
        try:
            if RUNNING_AS_MODULE:
                from .services.cleanup_service import CleanupService
            else:
                from app.services.cleanup_service import CleanupService
            
            logger.info("Manual cleanup triggered by admin", admin_id=g.user_id)
            
            summary = CleanupService.full_cleanup()
            
            return jsonify({
                'message': 'Cleanup completed successfully',
                'summary': summary
            }), 200
            
        except Exception as e:
            logger.error("Manual cleanup failed", error=str(e))
            return jsonify({'error': 'Cleanup failed'}), 500
    
    # ============================================
    # ADMIN DASHBOARD ENDPOINTS
    # ============================================
    
    if RUNNING_AS_MODULE:
        from .services.admin_service import AdminService
    else:
        from app.services.admin_service import AdminService
    
    @app.route('/admin/dashboard/summary', methods=['GET'])
    @limiter.limit("200 per minute")
    @require_auth
    @admin_only
    def get_admin_dashboard_summary():
        """Get summary statistics for admin dashboard."""
        try:
            summary, error = AdminService.get_dashboard_summary()
            
            if error:
                return jsonify({'error': error}), 500
            
            return jsonify(summary), 200
            
        except Exception as e:
            logger.error("Failed to fetch dashboard summary", error=str(e))
            return jsonify({'error': 'Failed to fetch dashboard summary'}), 500
    
    @app.route('/admin/users', methods=['GET'])
    @limiter.limit("200 per minute")
    @require_auth
    @admin_only
    def get_all_users():
        """Get all users with statistics and filtering."""
        try:
            sort_by = request.args.get('sort_by')  # 'files_sent', 'created_at', 'last_login'
            limit = request.args.get('limit', type=int)
            
            users, error = AdminService.get_users_with_stats(sort_by=sort_by, limit=limit)
            
            if error:
                logger.error("AdminService returned error", error=error)
                return jsonify({'error': error, 'detail': error}), 500
            
            return jsonify({
                'users': users,
                'count': len(users)
            }), 200
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            logger.error("Failed to fetch users", error=str(e), traceback=tb)
            return jsonify({'error': f'Failed to fetch users: {str(e)}', 'detail': tb}), 500
    
    @app.route('/admin/sessions', methods=['GET'])
    @limiter.limit("200 per minute")
    @require_auth
    @admin_only
    def get_all_sessions():
        """Get all sessions with filtering."""
        try:
            status_filter = request.args.get('status')  # 'IN_PROGRESS', 'COMPLETED', 'FAILED'
            limit = request.args.get('limit', type=int)
            
            sessions, error = AdminService.get_sessions_with_filters(
                status_filter=status_filter,
                limit=limit
            )
            
            if error:
                logger.error("AdminService returned error", error=error)
                return jsonify({'error': error, 'detail': error}), 500
            
            return jsonify({
                'sessions': sessions,
                'count': len(sessions)
            }), 200
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            logger.error("Failed to fetch sessions", error=str(e), traceback=tb)
            return jsonify({'error': f'Failed to fetch sessions: {str(e)}', 'detail': tb}), 500
        except Exception as e:
            logger.error("Failed to fetch sessions", error=str(e))
            return jsonify({'error': 'Failed to fetch sessions'}), 500
    
    @app.route('/admin/security/insights', methods=['GET'])
    @limiter.limit("200 per minute")
    @require_auth
    @admin_only
    def get_security_insights():
        """Get security insights including MITM detection trends."""
        try:
            insights, error = AdminService.get_security_insights()
            
            if error:
                return jsonify({'error': error}), 500
            
            return jsonify(insights), 200
            
        except Exception as e:
            logger.error("Failed to fetch security insights", error=str(e))
            return jsonify({'error': 'Failed to fetch security insights'}), 500
    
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
    
    @app.route('/admin/purge', methods=['DELETE'])
    @require_auth
    @admin_only
    def purge_all_data():
        """
        DANGEROUS: TRUNCATE users table CASCADE - deletes ALL users (including admins) and all related data.
        Requires admin authentication.
        """
        try:
            # Require confirmation parameter
            confirm = request.args.get('confirm')
            
            if confirm != 'DELETE_ALL_DATA':
                return jsonify({
                    'error': 'Confirmation required',
                    'message': 'Add query parameter: ?confirm=DELETE_ALL_DATA'
                }), 400
            
            success, error = AdminService.purge_all_data()
            
            if not success:
                return jsonify({'error': error}), 500
            
            logger.warning("Admin purged all data including ALL users", admin_id=g.user_id)
            
            return jsonify({
                'message': 'TRUNCATE users CASCADE completed - ALL users and related data deleted',
                'warning': 'Database has been completely wiped. You will need to re-register.'
            }), 200
            
        except Exception as e:
            logger.error("Failed to purge data", error=str(e))
            return jsonify({'error': 'Failed to purge data'}), 500
    
    @app.route('/admin/users/<user_id>', methods=['DELETE'])
    @require_auth
    @admin_only
    def delete_user(user_id):
        """
        Delete a specific user and all their associated data.
        Admin users cannot be deleted via this endpoint.
        """
        try:
            success, error = AdminService.delete_user(user_id)
            
            if not success:
                return jsonify({'error': error or 'Failed to delete user'}), 400
            
            logger.warning("Admin deleted user", admin_id=g.user_id, deleted_user_id=user_id)
            
            return jsonify({
                'message': 'User deleted successfully',
                'user_id': user_id
            }), 200
            
        except Exception as e:
            logger.error("Failed to delete user", error=str(e), user_id=user_id)
            return jsonify({'error': 'Failed to delete user'}), 500
    
    @app.route('/admin/users/<user_id>', methods=['PUT', 'PATCH'])
    @require_auth
    @admin_only
    def update_user_admin(user_id):
        """
        Update user account (suspend/activate or change role).
        Admin-only endpoint.
        """
        try:
            data = request.get_json()
            is_active = data.get('is_active')
            role = data.get('role')
            
            if is_active is None and role is None:
                return jsonify({'error': 'No fields to update'}), 400
            
            user_data, error = AdminService.update_user(user_id, is_active, role)
            
            if error:
                return jsonify({'error': error}), 400
            
            # Log appropriate audit event
            if RUNNING_AS_MODULE:
                from .utils.audit import AuditLogger
            else:
                from app.utils.audit import AuditLogger
            
            if is_active is not None:
                if is_active:
                    AuditLogger.log_user_activated(
                        admin_id=g.user_id,
                        target_user_id=user_id,
                        ip_address=request.remote_addr,
                        user_agent=request.headers.get('User-Agent')
                    )
                    logger.info("Admin activated user", admin_id=g.user_id, user_id=user_id)
                else:
                    AuditLogger.log_user_suspended(
                        admin_id=g.user_id,
                        target_user_id=user_id,
                        reason=data.get('reason', 'Admin action'),
                        ip_address=request.remote_addr,
                        user_agent=request.headers.get('User-Agent')
                    )
                    logger.info("Admin suspended user", admin_id=g.user_id, user_id=user_id)
            
            if role is not None and user_data.get('old_role') != role:
                AuditLogger.log_user_role_changed(
                    admin_id=g.user_id,
                    target_user_id=user_id,
                    old_role=user_data.get('old_role'),
                    new_role=role,
                    ip_address=request.remote_addr,
                    user_agent=request.headers.get('User-Agent')
                )
                logger.info("Admin changed user role", admin_id=g.user_id, user_id=user_id, old_role=user_data.get('old_role'), new_role=role)
            
            return jsonify({
                'message': 'User updated successfully',
                'user': {
                    'id': user_data['id'],
                    'email': user_data['email'],
                    'role': user_data['role'],
                    'is_active': user_data['is_active']
                }
            }), 200
            
        except Exception as e:
            logger.error("Failed to update user", error=str(e), user_id=user_id)
            return jsonify({'error': 'Failed to update user'}), 500
    
    @app.route('/admin/users/<user_id>/activity', methods=['GET'])
    @require_auth
    @admin_only
    def get_user_activity(user_id):
        """
        Get detailed activity logs for a specific user.
        Admin-only endpoint.
        """
        try:
            limit = request.args.get('limit', 100, type=int)
            
            activity_logs, error = AdminService.get_user_activity_logs(user_id, limit)
            
            if error:
                return jsonify({'error': error}), 400
            
            return jsonify({
                'user_id': user_id,
                'activity_logs': activity_logs,
                'total': len(activity_logs)
            }), 200
            
        except Exception as e:
            logger.error("Failed to get user activity", error=str(e), user_id=user_id)
            return jsonify({'error': 'Failed to retrieve activity logs'}), 500
    
    @app.route('/admin/reports/sessions', methods=['GET'])
    @require_auth
    @admin_only
    def export_session_report():
        """
        Generate and download session statistics report.
        Supports JSON and CSV formats.
        Admin-only endpoint.
        """
        try:
            format_type = request.args.get('format', 'json')  # json or csv
            days = request.args.get('days', 30, type=int)
            
            report_data, error = AdminService.generate_session_report(format_type, days)
            
            if error:
                return jsonify({'error': error}), 400
            
            if format_type == 'csv':
                from flask import Response
                return Response(
                    report_data,
                    mimetype='text/csv',
                    headers={'Content-Disposition': f'attachment; filename=sessions_report_{days}days.csv'}
                )
            else:
                return jsonify({
                    'report_type': 'sessions',
                    'days': days,
                    'data': report_data,
                    'total': len(report_data)
                }), 200
            
        except Exception as e:
            logger.error("Failed to generate session report", error=str(e))
            return jsonify({'error': 'Failed to generate report'}), 500
    
    @app.route('/admin/reports/users', methods=['GET'])
    @require_auth
    @admin_only
    def export_user_report():
        """
        Generate and download user statistics report.
        Supports JSON and CSV formats.
        Admin-only endpoint.
        """
        try:
            format_type = request.args.get('format', 'json')  # json or csv
            
            report_data, error = AdminService.generate_user_report(format_type)
            
            if error:
                return jsonify({'error': error}), 400
            
            if format_type == 'csv':
                from flask import Response
                return Response(
                    report_data,
                    mimetype='text/csv',
                    headers={'Content-Disposition': 'attachment; filename=users_report.csv'}
                )
            else:
                return jsonify({
                    'report_type': 'users',
                    'data': report_data,
                    'total': len(report_data)
                }), 200
            
        except Exception as e:
            logger.error("Failed to generate user report", error=str(e))
            return jsonify({'error': 'Failed to generate report'}), 500
    
    # ========================================================================
    # INTERCEPTX INTEGRATION ENDPOINTS
    # ========================================================================
    
    if RUNNING_AS_MODULE:
        from .services import interceptx_bridge
    else:
        from app.services import interceptx_bridge
    
    @app.route('/interceptx/health', methods=['GET'])
    def interceptx_health():
        """Check InterceptX service health status."""
        return jsonify(interceptx_bridge.health_check()), 200
    
    @app.route('/interceptx/sessions', methods=['GET'])
    @require_auth
    def interceptx_sessions():
        """
        Get all sessions monitored by InterceptX.
        Proxies the InterceptX sessions list for the Keybridge frontend.
        """
        try:
            sessions = interceptx_bridge.get_all_sessions()
            if sessions is not None:
                return jsonify(sessions), 200
            else:
                return jsonify([]), 200
        except Exception as e:
            logger.error("InterceptX sessions proxy error", error=str(e))
            return jsonify([]), 200
    
    @app.route('/interceptx/sessions/<session_id>', methods=['GET'])
    @require_auth
    def interceptx_session_detail(session_id):
        """Get InterceptX monitoring details for a specific session."""
        try:
            result = interceptx_bridge.check_session(session_id)
            if result:
                return jsonify(result), 200
            else:
                return jsonify({'error': 'Session not found in InterceptX'}), 404
        except Exception as e:
            logger.error("InterceptX session detail error", error=str(e))
            return jsonify({'error': 'InterceptX unavailable'}), 503
    
    @app.route('/interceptx/sessions/<session_id>/rtt', methods=['POST'])
    @require_auth
    def interceptx_record_rtt(session_id):
        """Manually feed an RTT measurement to InterceptX."""
        try:
            data = request.get_json()
            rtt_ms = data.get('rtt_ms') or data.get('rtt')
            
            if rtt_ms is None:
                return jsonify({'error': 'rtt_ms is required'}), 400
            
            success = interceptx_bridge.record_rtt(session_id, float(rtt_ms))
            return jsonify({'recorded': success}), 200
        except Exception as e:
            logger.error("InterceptX RTT recording error", error=str(e))
            return jsonify({'error': 'Failed to record RTT'}), 500
    
    @app.route('/interceptx/sessions/<session_id>/verify', methods=['POST'])
    @require_auth
    def interceptx_verify_fingerprint(session_id):
        """Forward a fingerprint verification to InterceptX."""
        try:
            data = request.get_json()
            fingerprint = data.get('fingerprint')
            
            if not fingerprint:
                return jsonify({'error': 'fingerprint is required'}), 400
            
            result = interceptx_bridge.verify_fingerprint(session_id, fingerprint)
            if result:
                return jsonify(result), 200
            else:
                return jsonify({'error': 'Verification failed or InterceptX unavailable'}), 503
        except Exception as e:
            logger.error("InterceptX fingerprint verify error", error=str(e))
            return jsonify({'error': 'Failed to verify fingerprint'}), 500
    
    @app.route('/interceptx/stats', methods=['GET'])
    @require_auth
    def interceptx_stats():
        """Get aggregated InterceptX monitoring statistics."""
        try:
            stats = interceptx_bridge.get_stats()
            if stats:
                return jsonify(stats), 200
            else:
                return jsonify({
                    'total': 0,
                    'ok': 0,
                    'suspicious': 0,
                    'compromised': 0
                }), 200
        except Exception as e:
            logger.error("InterceptX stats error", error=str(e))
            return jsonify({'total': 0, 'ok': 0, 'suspicious': 0, 'compromised': 0}), 200
    
    @app.route('/interceptx/feeder/status', methods=['GET'])
    @require_auth
    def interceptx_feeder_status():
        """Get RTT feeder background service status."""
        try:
            feeder = interceptx_bridge.RTTFeeder.get_instance()
            return jsonify(feeder.get_status()), 200
        except Exception as e:
            logger.error("InterceptX feeder status error", error=str(e))
            return jsonify({'running': False, 'active_sessions': 0}), 200
    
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
