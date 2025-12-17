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
