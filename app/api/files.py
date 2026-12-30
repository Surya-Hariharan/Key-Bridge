"""Routes for files."""
from io import BytesIO
from uuid import UUID

import structlog
from flask import g, jsonify, request, send_file

from app.accounts.access import require_auth
from app.audit.events import AuditLogger
from app.database.postgres import db_manager
from app.settings import settings
from app.transfers.sessions import SessionService
from app.transfers.encrypted_files import FileEncryptionService, TransferError

logger = structlog.get_logger(__name__)


def register_routes(app):
    @app.route('/sessions/<uuid:session_id>/upload', methods=['POST'])
    @require_auth
    def upload_file(session_id):
        file = request.files.get("file")
        if not file:
            return jsonify(error="A file is required"), 400
        try:
            limit = int(request.form.get("max_downloads", settings.DEFAULT_MAX_DOWNLOADS))
            if not -1 <= limit <= 10000:
                raise ValueError
        except (TypeError, ValueError):
            return jsonify(error="Invalid download limit"), 400

        paths = []
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """SELECT session_id FROM sessions WHERE session_id = %s AND sender_id = %s
                       AND status = 'PENDING' AND expires_at > NOW()
                       AND approach = 'oob' AND transfer_revoked_at IS NULL FOR UPDATE""",
                    (str(session_id), g.user_id),
                )
                if not cursor.fetchone():
                    return jsonify(error="Pending session not found"), 404
                stored = FileEncryptionService.store_files(
                    cursor, str(session_id), g.user_id,
                    [{"name": file.filename or "", "content": file.read()}], paths, limit,
                )
        except TransferError as exc:
            for path in paths:
                path.unlink(missing_ok=True)
            return jsonify(error=str(exc)), 400
        except Exception:
            for path in paths:
                path.unlink(missing_ok=True)
            logger.error("File upload failed")
            return jsonify(error="File upload failed"), 500
        return jsonify(stored[0]), 201

    @app.route('/sessions/<uuid:session_id>/access', methods=['POST'])
    @require_auth
    def access_file(session_id):
        if g.current_user.get("role") == "ADMIN":
            return jsonify(error="Administrators cannot download transfers"), 403
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="A file ID and invitation code are required"), 400
        try:
            file_id = str(UUID(data.get("file_id", "")))
        except (ValueError, TypeError, AttributeError):
            return jsonify(error="Invalid file ID"), 400
        grant = FileEncryptionService.issue_grant(
            str(session_id), file_id, g.user_id, data.get("client_key_half"),
        )
        if not grant:
            return jsonify(error="File access denied"), 403
        return jsonify(download_grant=grant, expires_in=120), 200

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

    @app.route('/sessions/<uuid:session_id>/download/<uuid:file_id>', methods=['GET'])
    @require_auth
    def download_file(session_id, file_id):
        if request.method != 'GET':
            return '', 405
        if g.current_user.get("role") == "ADMIN":
            return jsonify(error="Administrators cannot download transfers"), 403
        grant = request.headers.get("X-Download-Grant", "")
        if not grant or len(grant) > 128:
            return jsonify(error="A valid download grant is required"), 403
        result = FileEncryptionService.redeem_grant(str(session_id), str(file_id), g.user_id, grant)
        if result is None:
            return jsonify(error="File access denied"), 403
        plaintext, filename = result
        AuditLogger.log_event(
            action="FILE_DOWNLOADED", resource_type="encrypted_file",
            user_id=g.user_id, session_id=str(session_id), resource_id=str(file_id),
        )
        return send_file(BytesIO(plaintext), mimetype="application/octet-stream",
                         as_attachment=True, download_name=filename)

    @app.route('/sessions/<uuid:session_id>/revoke-key', methods=['POST'])
    @require_auth
    def revoke_key_fragment(session_id):
        with db_manager.get_cursor() as cursor:
            cursor.execute(
                """UPDATE sessions SET transfer_revoked_at = COALESCE(transfer_revoked_at, NOW())
                   WHERE session_id = %s AND sender_id = %s RETURNING session_id""",
                (str(session_id), g.user_id),
            )
            if not cursor.fetchone():
                return jsonify(error="Session not found"), 404
        AuditLogger.log_event(
            action="FILE_ACCESS_REVOKED", resource_type="session",
            user_id=g.user_id, session_id=str(session_id),
        )
        return jsonify(message="File access revoked"), 200
