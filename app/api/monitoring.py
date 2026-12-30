"""Routes for monitoring."""
from flask import jsonify

from app.accounts.access import admin_only, require_auth
from app.monitoring import interceptx


def register_routes(app):
    @app.route('/interceptx/health', methods=['GET'])
    @require_auth
    @admin_only
    def interceptx_health():
        status = interceptx.health_check()
        available = status.get("status") in {"healthy", "ok"} or status.get("available") is True
        return jsonify(status), 200 if available else 503

    @app.route('/interceptx/sessions', methods=['GET'])
    @require_auth
    @admin_only
    def interceptx_sessions():
        sessions = interceptx.get_all_sessions()
        if sessions is None:
            return jsonify(error="InterceptX unavailable"), 503
        return jsonify(sessions)

    @app.route('/interceptx/sessions/<uuid:session_id>', methods=['GET'])
    @require_auth
    @admin_only
    def interceptx_session_detail(session_id):
        result = interceptx.check_session(str(session_id))
        if result is None:
            return jsonify(error="InterceptX session unavailable"), 503
        return jsonify(result)

    @app.route('/interceptx/stats', methods=['GET'])
    @require_auth
    @admin_only
    def interceptx_stats():
        stats = interceptx.get_stats()
        if stats is None:
            return jsonify(error="InterceptX unavailable"), 503
        return jsonify(stats)
