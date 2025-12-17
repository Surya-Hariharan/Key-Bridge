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
    
    # TODO: Add authentication endpoints (register, login, etc.)
    # TODO: Add session management endpoints
    # TODO: Add agent/AI endpoints
    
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
