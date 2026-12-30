"""Assemble the Key-Bridge WSGI application."""
import logging
import os

import structlog
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.middleware.proxy_fix import ProxyFix

from app.api import accounts, admin, files, health, monitoring, transfers
from app.infrastructure.postgres import db_manager
from app.maintenance.scheduler import start_scheduler, stop_scheduler
from app.settings import settings


structlog.configure(
    wrapper_class=structlog.make_filtering_bound_logger(
        getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO)
    )
)
logger = structlog.get_logger(__name__)


def create_app():
    """
    Flask application factory.
    Creates and configures the Flask application with database connection pooling.
    """
    # Create Flask app
    app = Flask(__name__)
    if settings.TRUSTED_PROXY_HOPS:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=settings.TRUSTED_PROXY_HOPS,
                               x_proto=settings.TRUSTED_PROXY_HOPS)

    @app.after_request
    def response_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        if settings.APP_ENV in {"staging", "production"}:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        return response

    @app.errorhandler(500)
    def internal_error(_):
        return jsonify(error="Internal server error"), 500

    # Configure CORS for frontend communication
    CORS(app, resources={
        r"/*": {
            "origins": settings.CORS_ORIGINS.split(","),
            "methods": ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization", "X-Download-Grant"],
            "expose_headers": ["Content-Type", "Authorization"],
            "supports_credentials": False
        }
    })

    # Initialize rate limiter
    limiter = Limiter(
        app=app,
        key_func=get_remote_address,
        default_limits=["1000 per hour", "100 per minute"],
        storage_uri=settings.RATE_LIMIT_STORAGE_URI,
        swallow_errors=False
    )

    @limiter.request_filter
    def is_preflight():
        return request.method == 'OPTIONS'

    # File upload configuration
    app.config['MAX_CONTENT_LENGTH'] = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    app.config['ALLOWED_EXTENSIONS'] = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'doc', 'docx', 'zip', 'rar', '7z'}

    # Load configuration
    app.config['SECRET_KEY'] = settings.SESSION_SECRET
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

    # Start maintenance scheduler for cleanup tasks
    try:
        if settings.ENABLE_MAINTENANCE:
            start_scheduler()
            logger.info('Maintenance scheduler started')
    except Exception as e:
        logger.warning("Failed to start maintenance scheduler", error=str(e))

    # Register cleanup handler for app shutdown
    import atexit

    def cleanup():
        logger.info("Shutting down Flask application")
        stop_scheduler()
        db_manager.close_pool()

    atexit.register(cleanup)

    health.register_routes(app)
    accounts.register_routes(app, limiter)
    transfers.register_routes(app)
    admin.register_routes(app, limiter)
    files.register_routes(app)
    monitoring.register_routes(app)

    logger.info("Flask application initialized successfully")
    return app
