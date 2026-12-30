"""Routes for transfers."""
import structlog
from flask import g, jsonify, request

from app.accounts.access import require_auth
from app.audit.events import AuditLogger
from app.database.postgres import db_manager
from app.settings import settings
from app.transfers.invitation_outbox import deliver_invitation
from app.transfers.sessions import SessionService
from app.transfers.encrypted_files import TransferError

logger = structlog.get_logger(__name__)


def register_routes(app):
    @app.route('/sessions/create', methods=['POST'])
    @require_auth
    def create_session():
        data = request.get_json(silent=True) if request.is_json else request.form
        if data is None or not hasattr(data, "get"):
            return jsonify(error="Provide a valid session request"), 400
        receiver = data.get("receiver_email")
        message = data.get("message", "")
        if not isinstance(receiver, str) or not 3 <= len(receiver.strip()) <= 255 or "@" not in receiver:
            return jsonify(error="A recipient email is required"), 400
        if not isinstance(message, str) or len(message) > 2000:
            return jsonify(error="Message must be at most 2000 characters"), 400
        if data.get("approach", "oob") != "oob":
            return jsonify(error="Only email invitations are supported"), 400
        uploads = [] if request.is_json else request.files.getlist("files")
        if len(uploads) > settings.MAX_FILES_PER_SESSION:
            return jsonify(error="Too many files"), 400
        try:
            hours = int(data.get("expires_hours", settings.DEFAULT_KEY_EXPIRY_HOURS))
            if not 1 <= hours <= 720:
                raise ValueError
        except (TypeError, ValueError):
            return jsonify(error="Expiry must be between 1 and 720 hours"), 400
        files = [{"name": file.filename or "", "content": file.read()} for file in uploads]
        try:
            session = SessionService.create_session(
                g.user_id, receiver.strip().lower(), g.current_user["email"], message, hours, files
            )
        except TransferError as exc:
            return jsonify(error=str(exc)), 400
        except Exception:
            logger.error("Session creation failed")
            return jsonify(error="Failed to create session"), 500

        AuditLogger.log_session_created(
            user_id=g.user_id, session_id=session["session_id"],
            receiver_email=session["receiver_email"], ip_address=request.remote_addr,
            user_agent=request.headers.get("User-Agent"),
        )
        try:
            email_sent = deliver_invitation(session["session_id"])
        except Exception:
            logger.error("Invitation delivery deferred", session_id=session["session_id"])
            email_sent = False
        return jsonify(session=session, approach='oob', email_sent=email_sent,
                       delivery_status='sent' if email_sent else 'queued'), 201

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
            data = request.get_json(silent=True) or {}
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
            key_share = data.get('key_share')

            if not session_id:
                return jsonify({'error': 'session_id is required'}), 400

            if not isinstance(key_share, str) or not key_share or len(key_share) > 256:
                return jsonify(error='An invitation code is required'), 400

            # Join session with expiry validation
            session = SessionService.join_session(
                session_id=session_id,
                receiver_id=g.user_id,
                key_share=key_share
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
        if settings.APP_ENV in {"staging", "production"}:
            return jsonify(error="Session not found"), 404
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
                security_issue='Server can intercept and decrypt all files'
            )

            # Also log to console for demonstration
            print("=" * 80)
            print("🚨 MITM VULNERABILITY DEMONSTRATION 🚨")
            print("=" * 80)
            print(f"Session ID: {session_id}")
            print(f"User ID: {g.user_id}")
            print(f"Role: {result.get('role', 'unknown')}")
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
