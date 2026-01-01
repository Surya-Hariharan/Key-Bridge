"""
Admin Service
Handles administrative operations like user management, session monitoring, and security insights.
"""

from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from app.database import db_manager


class AdminService:
    """Service for admin-only operations"""
    
    @staticmethod
    def get_users_with_stats(
        sort_by: Optional[str] = None,
        limit: Optional[int] = None
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Get all users with statistics
        
        Args:
            sort_by: Sort criteria ('files_sent', 'created_at', 'last_login')
            limit: Maximum number of users to return
            
        Returns:
            Tuple of (user list, error message)
        """
        try:
            # Base query to get users with session counts
            query = """
                SELECT 
                    u.id,
                    u.email,
                    u.name,
                    u.role,
                    u.is_active,
                    u.created_at,
                    u.last_login_at,
                    COUNT(DISTINCT s.session_id) FILTER (WHERE s.sender_id = u.id) as sessions_sent,
                    COUNT(DISTINCT s.session_id) FILTER (WHERE s.receiver_id = u.id) as sessions_received,
                    COUNT(DISTINCT ef.id) FILTER (WHERE ef.uploaded_by = u.id) as files_uploaded
                FROM users u
                LEFT JOIN sessions s ON (u.id = s.sender_id OR u.id = s.receiver_id)
                LEFT JOIN encrypted_files ef ON u.id = ef.uploaded_by
                GROUP BY u.id, u.email, u.name, u.role, u.is_active, u.created_at, u.last_login_at
            """
            
            # Add sorting
            if sort_by == 'sessions_sent':
                query += " ORDER BY sessions_sent DESC"
            elif sort_by == 'created_at_asc':
                query += " ORDER BY u.created_at ASC"
            elif sort_by == 'created_at_desc':
                query += " ORDER BY u.created_at DESC"
            elif sort_by == 'last_login':
                query += " ORDER BY u.last_login_at DESC NULLS LAST"
            else:
                query += " ORDER BY u.created_at DESC"
            
            # Add limit
            if limit:
                query += f" LIMIT {int(limit)}"
            
            users = db_manager.execute_query(query, None)
            
            # Convert to list of dicts
            user_list = []
            for user in users:
                user_list.append({
                    'id': str(user[0]),
                    'email': user[1],
                    'name': user[2],
                    'role': user[3],
                    'is_active': user[4],
                    'created_at': user[5].isoformat() if user[5] else None,
                    'last_login_at': user[6].isoformat() if user[6] else None,
                    'sessions_sent': user[7] or 0,
                    'sessions_received': user[8] or 0,
                    'files_uploaded': user[9] or 0
                })
            
            return user_list, None
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            error_msg = f"Failed to fetch users: {str(e)}\\n{tb}"
            print(error_msg)  # Print to console for debugging
            return [], error_msg
    
    @staticmethod
    def get_sessions_with_filters(
        status_filter: Optional[str] = None,
        limit: Optional[int] = None
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Get all sessions with optional status filtering
        
        Args:
            status_filter: Filter by status ('PENDING', 'ACTIVE', 'COMPLETED', 'FAILED', 'EXPIRED')
            limit: Maximum number of sessions to return
            
        Returns:
            Tuple of (session list, error message)
        """
        try:
            query = """
                SELECT 
                    s.session_id,
                    s.sender_id,
                    s.receiver_id,
                    s.status,
                    s.file_name,
                    s.file_size,
                    s.created_at,
                    s.activated_at,
                    s.completed_at,
                    s.expires_at,
                    sender.email as sender_email,
                    sender.name as sender_name,
                    receiver.email as receiver_email,
                    receiver.name as receiver_name,
                    COUNT(ef.id) as file_count
                FROM sessions s
                LEFT JOIN users sender ON s.sender_id = sender.id
                LEFT JOIN users receiver ON s.receiver_id = receiver.id
                LEFT JOIN encrypted_files ef ON s.session_id = ef.session_id
            """
            
            params = []
            if status_filter:
                if status_filter == 'IN_PROGRESS':
                    query += " WHERE s.status IN ('PENDING', 'ACTIVE')"
                elif status_filter == 'COMPLETED':
                    query += " WHERE s.status = 'COMPLETED'"
                elif status_filter == 'FAILED':
                    query += " WHERE s.status IN ('FAILED', 'EXPIRED')"
                else:
                    query += " WHERE s.status = %s"
                    params.append(status_filter)
            
            query += " GROUP BY s.session_id, s.sender_id, s.receiver_id, s.status, s.file_name, s.file_size, s.created_at, s.activated_at, s.completed_at, s.expires_at, sender.email, sender.name, receiver.email, receiver.name"
            query += " ORDER BY s.created_at DESC"
            
            if limit:
                query += f" LIMIT {int(limit)}"
            
            # Pass tuple of params or None if empty
            query_params = tuple(params) if params else None
            sessions = db_manager.execute_query(query, query_params)
            
            session_list = []
            for session in sessions:
                session_list.append({
                    'session_id': session[0],
                    'sender_id': str(session[1]) if session[1] else None,
                    'receiver_id': str(session[2]) if session[2] else None,
                    'status': session[3],
                    'file_name': session[4],
                    'file_size': session[5],
                    'created_at': session[6].isoformat() if session[6] else None,
                    'activated_at': session[7].isoformat() if session[7] else None,
                    'completed_at': session[8].isoformat() if session[8] else None,
                    'expires_at': session[9].isoformat() if session[9] else None,
                    'sender_email': session[10],
                    'sender_name': session[11],
                    'receiver_email': session[12],
                    'receiver_name': session[13],
                    'file_count': session[14] or 0
                })
            
            return session_list, None
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            error_msg = f"Failed to fetch sessions: {str(e)}\n{tb}"
            print(error_msg)  # Print to console for debugging
            return [], error_msg
    
    @staticmethod
    def get_security_insights() -> Tuple[Dict[str, Any], Optional[str]]:
        """
        Get security insights including MITM attack detection
        
        Returns:
            Tuple of (insights dict, error message)
        """
        try:
            # Get failed/expired sessions (potential MITM attacks)
            mitm_query = """
                SELECT 
                    DATE(created_at) as date,
                    COUNT(*) as failed_count
                FROM sessions
                WHERE status IN ('FAILED', 'EXPIRED')
                AND created_at > NOW() - INTERVAL '30 days'
                GROUP BY DATE(created_at)
                ORDER BY date ASC
            """
            
            mitm_data = db_manager.execute_query(mitm_query)
            
            # Get overall session statistics
            stats_query = """
                SELECT 
                    COUNT(*) FILTER (WHERE status = 'COMPLETED') as successful,
                    COUNT(*) FILTER (WHERE status IN ('FAILED', 'EXPIRED')) as failed,
                    COUNT(*) FILTER (WHERE status IN ('PENDING', 'ACTIVE')) as in_progress,
                    COUNT(*) as total
                FROM sessions
            """
            
            stats = db_manager.execute_query(stats_query)[0]
            
            # Get recent audit log entries for security events
            audit_query = """
                SELECT 
                    action,
                    COUNT(*) as count
                FROM audit_logs
                WHERE created_at > NOW() - INTERVAL '7 days'
                AND action IN ('SESSION_FAILED', 'LOGIN_FAILED', 'UNAUTHORIZED_ACCESS')
                GROUP BY action
            """
            
            audit_data = db_manager.execute_query(audit_query)
            
            # Format MITM trend data
            mitm_trend = []
            for row in mitm_data:
                mitm_trend.append({
                    'date': row[0].isoformat() if row[0] else None,
                    'attacks': row[1]
                })
            
            # Calculate security score (0-100)
            total = stats[3] or 1  # Avoid division by zero
            success_rate = (stats[0] or 0) / total * 100
            failure_rate = (stats[1] or 0) / total * 100
            
            # Security score based on success rate
            if success_rate >= 95:
                security_score = 100
                security_level = 'EXCELLENT'
            elif success_rate >= 85:
                security_score = 85
                security_level = 'GOOD'
            elif success_rate >= 70:
                security_score = 70
                security_level = 'MODERATE'
            else:
                security_score = 50
                security_level = 'NEEDS_ATTENTION'
            
            insights = {
                'session_stats': {
                    'successful': stats[0] or 0,
                    'failed': stats[1] or 0,
                    'in_progress': stats[2] or 0,
                    'total': stats[3] or 0,
                    'success_rate': round(success_rate, 2),
                    'failure_rate': round(failure_rate, 2)
                },
                'mitm_trend': mitm_trend,
                'security_score': security_score,
                'security_level': security_level,
                'total_potential_attacks': stats[1] or 0,
                'recent_security_events': [
                    {'action': row[0], 'count': row[1]} for row in audit_data
                ]
            }
            
            return insights, None
            
        except Exception as e:
            return {}, f"Failed to fetch security insights: {str(e)}"
    
    @staticmethod
    def delete_user(user_id: str) -> Tuple[bool, Optional[str]]:
        """
        Delete a specific user and all their associated data.
        Admin users cannot be deleted.
        
        Args:
            user_id: UUID of the user to delete
            
        Returns:
            Tuple of (success boolean, error message)
        """
        try:
            # Check if user exists and is not an admin
            user_check = db_manager.execute_query(
                "SELECT role, email FROM users WHERE id = %s",
                (user_id,)
            )
            if not user_check:
                return False, "User not found"
            if user_check[0][0] == 'ADMIN':
                return False, "Cannot delete admin users"

            # Delete in reverse order of dependencies
            try:
                db_manager.execute_update(
                    """
                    DELETE FROM vrh_records 
                    WHERE session_id IN (
                        SELECT session_id FROM sessions 
                        WHERE sender_id = %s OR receiver_id = %s
                    )
                    """,
                    (user_id, user_id)
                )
                db_manager.execute_update(
                    """
                    DELETE FROM key_fragments 
                    WHERE session_id IN (
                        SELECT session_id FROM sessions 
                        WHERE sender_id = %s OR receiver_id = %s
                    )
                    """,
                    (user_id, user_id)
                )
                db_manager.execute_update(
                    """
                    DELETE FROM oob_deliveries 
                    WHERE session_id IN (
                        SELECT session_id FROM sessions 
                        WHERE sender_id = %s OR receiver_id = %s
                    )
                    """,
                    (user_id, user_id)
                )
                db_manager.execute_update(
                    "DELETE FROM encrypted_files WHERE uploaded_by = %s",
                    (user_id,)
                )
                db_manager.execute_update(
                    """
                    DELETE FROM dh_keys 
                    WHERE session_id IN (
                        SELECT session_id FROM sessions 
                        WHERE sender_id = %s OR receiver_id = %s
                    )
                    """,
                    (user_id, user_id)
                )
                db_manager.execute_update(
                    "DELETE FROM sessions WHERE sender_id = %s OR receiver_id = %s",
                    (user_id, user_id)
                )
                db_manager.execute_update(
                    "DELETE FROM refresh_tokens WHERE user_id = %s",
                    (user_id,)
                )
                db_manager.execute_update(
                    "DELETE FROM audit_logs WHERE user_id = %s",
                    (user_id,)
                )
                db_manager.execute_update(
                    "DELETE FROM users WHERE id = %s",
                    (user_id,)
                )
            except Exception as sub_e:
                import traceback
                tb = traceback.format_exc()
                return False, f"Failed to delete user (DB error): {str(sub_e)}\n{tb}"
            return True, None
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            return False, f"Failed to delete user (outer error): {str(e)}\n{tb}"
    
    @staticmethod
    def purge_all_data() -> Tuple[bool, Optional[str]]:
        """
        Delete all users (except admins) and all sessions
        
        Returns:
            Tuple of (success boolean, error message)
        """
        try:
            # Delete all crypto-related data first (due to foreign key constraints)
            db_manager.execute_update(
                "DELETE FROM vrh_records WHERE session_id IS NOT NULL"
            )
            
            # Delete key fragments
            db_manager.execute_update(
                "DELETE FROM key_fragments WHERE session_id IS NOT NULL"
            )
            
            # Delete OOB deliveries
            db_manager.execute_update(
                "DELETE FROM oob_deliveries WHERE session_id IS NOT NULL"
            )
            
            # Delete encrypted files
            db_manager.execute_update(
                "DELETE FROM encrypted_files WHERE uploaded_by IS NOT NULL"
            )
            
            # Delete DH keys
            db_manager.execute_update(
                "DELETE FROM dh_keys WHERE session_id IS NOT NULL"
            )
            
            # Delete all sessions
            db_manager.execute_update(
                "DELETE FROM sessions WHERE sender_id IS NOT NULL OR receiver_id IS NOT NULL"
            )
            
            # Delete all non-admin users
            db_manager.execute_update(
                "DELETE FROM users WHERE role != 'ADMIN'"
            )
            
            return True, None
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            return False, f"Failed to purge data: {str(e)}\n{tb}"
    
    @staticmethod
    def get_dashboard_summary() -> Tuple[Dict[str, Any], Optional[str]]:
        """
        Get summary statistics for admin dashboard
        
        Returns:
            Tuple of (summary dict, error message)
        """
        try:
            # Get summary counts
            query = """
                SELECT 
                    (SELECT COUNT(*) FROM users WHERE role != 'ADMIN') as total_users,
                    (SELECT COUNT(*) FROM users WHERE is_active = true AND role != 'ADMIN') as active_users,
                    (SELECT COUNT(*) FROM sessions) as total_sessions,
                    (SELECT COUNT(*) FROM sessions WHERE status IN ('PENDING', 'ACTIVE')) as active_sessions,
                    (SELECT COUNT(*) FROM sessions WHERE status IN ('FAILED', 'EXPIRED')) as failed_sessions,
                    (SELECT COUNT(*) FROM encrypted_files) as total_files
            """
            
            result = db_manager.execute_query(query, None)[0]
            
            # Also get basic user list for online status tracking
            users_query = """
                SELECT id, email, last_login_at
                FROM users
                ORDER BY created_at DESC
            """
            
            users_result = db_manager.execute_query(users_query, None)
            users_list = []
            for user in users_result:
                users_list.append({
                    'id': str(user[0]),
                    'email': user[1],
                    'last_login_at': user[2].isoformat() if user[2] else None
                })
            
            summary = {
                'total_users': result[0] or 0,
                'active_users': result[1] or 0,
                'total_sessions': result[2] or 0,
                'active_sessions': result[3] or 0,
                'failed_sessions': result[4] or 0,
                'total_files': result[5] or 0,
                'users': users_list  # Include users for online status tracking
            }
            
            return summary, None
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            error_msg = f"Failed to fetch dashboard summary: {str(e)}\\n{tb}"
            print(error_msg)
            return {}, error_msg
