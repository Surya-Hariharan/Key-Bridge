"""Routes for health."""
from datetime import datetime, timezone

import structlog
from flask import jsonify

from app.infrastructure.postgres import db_manager

logger = structlog.get_logger(__name__)


def register_routes(app):
    @app.route("/live")
    def live():
        return jsonify(status="alive")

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
