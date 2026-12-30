"""Routes for admin."""
from datetime import datetime, timezone

import structlog
from flask import g, jsonify, request

from app.accounts.access import admin_only, require_auth
from app.admin.service import AdminService
from app.audit.events import AuditLogger
from app.infrastructure.postgres import db_manager
from app.maintenance.cleanup import CleanupService

logger = structlog.get_logger(__name__)


def register_routes(app, limiter):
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

    @app.route('/admin/cleanup/trigger', methods=['POST'])
    @require_auth
    @admin_only
    def trigger_cleanup():
        """
        Manually trigger cleanup routine (admin only).
        Useful for testing or immediate cleanup needs.
        """
        try:
            logger.info("Manual cleanup triggered by admin", admin_id=g.user_id)

            summary = CleanupService.full_cleanup()

            return jsonify({
                'message': 'Cleanup completed successfully',
                'summary': summary
            }), 200

        except Exception as e:
            logger.error("Manual cleanup failed", error=str(e))
            return jsonify({'error': 'Cleanup failed'}), 500

    @app.route('/admin/dashboard/summary', methods=['GET'])
    @limiter.limit("200 per minute")
    @require_auth
    @admin_only
    def get_admin_dashboard_summary():
        """Get summary statistics for admin dashboard."""
        try:
            summary, error = AdminService.get_dashboard_summary()

            if error:
                return jsonify(error='Request could not be completed'), 400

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
            limit = max(1, min(request.args.get('limit', 100, type=int), 200))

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
            return jsonify({'error': 'Failed to fetch users', 'detail': 'Internal error'}), 500

    @app.route('/admin/sessions', methods=['GET'])
    @limiter.limit("200 per minute")
    @require_auth
    @admin_only
    def get_all_sessions():
        """Get all sessions with filtering."""
        try:
            status_filter = request.args.get('status')  # 'IN_PROGRESS', 'COMPLETED', 'FAILED'
            limit = max(1, min(request.args.get('limit', 100, type=int), 200))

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
            return jsonify({'error': 'Failed to fetch sessions', 'detail': 'Internal error'}), 500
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
                return jsonify(error='Request could not be completed'), 400

            return jsonify(insights), 200

        except Exception as e:
            logger.error("Failed to fetch security insights", error=str(e))
            return jsonify({'error': 'Failed to fetch security insights'}), 500

    @app.route('/admin/users/<user_id>', methods=['DELETE'])
    @require_auth
    @admin_only
    def delete_user(user_id):
        """
        Delete a specific user and all their associated data.
        Admin users cannot be deleted via this endpoint.
        """
        try:
            success, error = AdminService.delete_user(user_id, g.user_id)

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

            user_data, error = AdminService.update_user(user_id, is_active, role, g.user_id)

            if error:
                return jsonify(error='Request could not be completed'), 400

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
            limit = max(1, min(request.args.get('limit', 100, type=int), 200))

            activity_logs, error = AdminService.get_user_activity_logs(user_id, limit)

            if error:
                return jsonify(error='Request could not be completed'), 400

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
            days = max(1, min(request.args.get('days', 30, type=int), 365))

            report_data, error = AdminService.generate_session_report(format_type, days)

            if error:
                return jsonify(error='Request could not be completed'), 400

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
                return jsonify(error='Request could not be completed'), 400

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
