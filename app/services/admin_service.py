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
                # Handle comma-separated status values (e.g., "PENDING,IN_PROGRESS")
                if ',' in status_filter:
                    raw_statuses = [s.strip() for s in status_filter.split(',')]
                    statuses = []
                    
                    # Translate UI-friendly status names to actual DB enum values
                    for status in raw_statuses:
                        if status == 'IN_PROGRESS':
                            # IN_PROGRESS is not a session_status enum - map to PENDING and ACTIVE
                            statuses.extend(['PENDING', 'ACTIVE'])
                        elif status in ['PENDING', 'ACTIVE', 'COMPLETED', 'SUSPENDED', 'EXPIRED', 'FAILED']:
                            # Valid session_status enum values
                            statuses.append(status)
                        else:
                            # Unknown status - skip it
                            print(f"[WARNING] Unknown status '{status}' - ignoring")
                    
                    if statuses:
                        # Remove duplicates while preserving order
                        statuses = list(dict.fromkeys(statuses))
                        placeholders = ','.join(['%s'] * len(statuses))
                        query += f" WHERE s.status IN ({placeholders})"
                        params.extend(statuses)
                        print(f"[DEBUG] Multi-status filter: {statuses}")  # Debug logging
                elif status_filter == 'IN_PROGRESS':
                    # Translate IN_PROGRESS to actual session statuses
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
            
            # Debug logging
            print(f"[DEBUG] Final query: {query}")
            print(f"[DEBUG] Query params: {params}")
            
            # Pass tuple of params or None if empty
            query_params = tuple(params) if params else None
            sessions = db_manager.execute_query(query, query_params)
            
            # Return empty list if no sessions found (not an error)
            if not sessions:
                return [], None
            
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
            # Validate UUID format
            import uuid
            try:
                uuid.UUID(user_id)
            except (ValueError, AttributeError, TypeError):
                return False, f"Invalid user ID format: {user_id}"
            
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
        TRUNCATE all users and all related data using CASCADE.
        This deletes EVERYTHING including admin users!
        
        Returns:
            Tuple of (success boolean, error message)
        """
        try:
            # TRUNCATE users table CASCADE - this will automatically
            # cascade to all tables that have foreign keys to users
            # (sessions, encrypted_files, vrh_records, key_fragments, etc.)
            db_manager.execute_update(
                "TRUNCATE TABLE users CASCADE"
            )
            
            return True, None
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            return False, f"Failed to purge data: {str(e)}\n{tb}"
    
    @staticmethod
    def update_user(
        user_id: str,
        is_active: Optional[bool] = None,
        role: Optional[str] = None
    ) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
        """
        Update user account (suspend/activate or change role)
        
        Args:
            user_id: UUID of the user to update
            is_active: True to activate, False to suspend
            role: New role (NORMAL_USER or ADMIN)
            
        Returns:
            Tuple of (updated user dict, error message)
        """
        try:
            # Validate UUID format
            import uuid
            try:
                uuid.UUID(user_id)
            except (ValueError, AttributeError, TypeError):
                return None, f"Invalid user ID format: {user_id}"
            
            # Check if user exists
            user_check = db_manager.execute_query(
                "SELECT id, email, role, is_active FROM users WHERE id = %s",
                (user_id,)
            )
            if not user_check:
                return None, "User not found"
            
            old_role = user_check[0][2]
            old_is_active = user_check[0][3]
            
            # Build dynamic update query
            update_fields = []
            params = []
            
            if is_active is not None:
                update_fields.append("is_active = %s")
                params.append(is_active)
            
            if role is not None:
                if role not in ['NORMAL_USER', 'ADMIN']:
                    return None, "Invalid role. Must be NORMAL_USER or ADMIN"
                update_fields.append("role = %s")
                params.append(role)
            
            if not update_fields:
                return None, "No fields to update"
            
            params.append(user_id)
            query = f"UPDATE users SET {', '.join(update_fields)} WHERE id = %s RETURNING id, email, role, is_active"
            
            result = db_manager.execute_query(query, tuple(params))
            
            if result:
                return {
                    'id': str(result[0][0]),
                    'email': result[0][1],
                    'role': result[0][2],
                    'is_active': result[0][3],
                    'old_role': old_role,
                    'old_is_active': old_is_active
                }, None
            
            return None, "Failed to update user"
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            error_msg = f"Failed to update user: {str(e)}\n{tb}"
            return None, error_msg
    
    @staticmethod
    def get_user_activity_logs(
        user_id: str,
        limit: int = 100
    ) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        Get detailed activity logs for a specific user
        
        Args:
            user_id: UUID of the user
            limit: Maximum number of logs to return
            
        Returns:
            Tuple of (activity log list, error message)
        """
        try:
            # Validate UUID format
            import uuid
            try:
                uuid.UUID(user_id)
            except (ValueError, AttributeError, TypeError):
                return [], f"Invalid user ID format: {user_id}"
            
            query = """
                SELECT 
                    al.id,
                    al.action,
                    al.resource_type,
                    al.resource_id,
                    al.status,
                    al.ip_address,
                    al.user_agent,
                    al.metadata,
                    al.created_at,
                    al.session_id
                FROM audit_logs al
                WHERE al.user_id = %s
                ORDER BY al.created_at DESC
                LIMIT %s
            """
            
            results = db_manager.execute_query(query, (user_id, limit))
            
            activity_logs = []
            for row in results:
                activity_logs.append({
                    'id': str(row[0]),
                    'action': row[1],
                    'resource_type': row[2],
                    'resource_id': str(row[3]) if row[3] else None,
                    'status': row[4],
                    'ip_address': row[5],
                    'user_agent': row[6],
                    'metadata': row[7],
                    'created_at': row[8].isoformat() if row[8] else None,
                    'session_id': str(row[9]) if row[9] else None
                })
            
            return activity_logs, None
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            error_msg = f"Failed to fetch activity logs: {str(e)}\n{tb}"
            return [], error_msg
    
    @staticmethod
    def generate_session_report(
        format_type: str = 'json',
        days: int = 30
    ) -> Tuple[Optional[Any], Optional[str]]:
        """
        Generate downloadable session statistics report
        
        Args:
            format_type: 'json' or 'csv'
            days: Number of days to include in report
            
        Returns:
            Tuple of (report data, error message)
        """
        try:
            query = """
                SELECT 
                    s.session_id,
                    s.status,
                    s.created_at,
                    s.expires_at,
                    s.completed_at,
                    sender.email as sender_email,
                    receiver.email as receiver_email,
                    COUNT(ef.id) as file_count,
                    s.approach
                FROM sessions s
                LEFT JOIN users sender ON s.sender_id = sender.id
                LEFT JOIN users receiver ON s.receiver_id = receiver.id
                LEFT JOIN encrypted_files ef ON s.session_id = ef.session_id
                WHERE s.created_at > NOW() - INTERVAL '%s days'
                GROUP BY s.session_id, sender.email, receiver.email
                ORDER BY s.created_at DESC
            """
            
            results = db_manager.execute_query(query, (days,))
            
            report_data = []
            for row in results:
                report_data.append({
                    'session_id': str(row[0]),
                    'status': row[1],
                    'created_at': row[2].isoformat() if row[2] else None,
                    'expires_at': row[3].isoformat() if row[3] else None,
                    'completed_at': row[4].isoformat() if row[4] else None,
                    'sender_email': row[5],
                    'receiver_email': row[6],
                    'file_count': row[7] or 0,
                    'approach': row[8]
                })
            
            if format_type == 'csv':
                import csv
                from io import StringIO
                
                output = StringIO()
                if report_data:
                    writer = csv.DictWriter(output, fieldnames=report_data[0].keys())
                    writer.writeheader()
                    writer.writerows(report_data)
                
                return output.getvalue(), None
            else:
                return report_data, None
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            error_msg = f"Failed to generate report: {str(e)}\n{tb}"
            return None, error_msg
    
    @staticmethod
    def generate_user_report(
        format_type: str = 'json'
    ) -> Tuple[Optional[Any], Optional[str]]:
        """
        Generate downloadable user statistics report
        
        Args:
            format_type: 'json' or 'csv'
            
        Returns:
            Tuple of (report data, error message)
        """
        try:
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
                    COUNT(DISTINCT ef.id) as files_uploaded
                FROM users u
                LEFT JOIN sessions s ON (u.id = s.sender_id OR u.id = s.receiver_id)
                LEFT JOIN encrypted_files ef ON u.id = ef.uploaded_by
                WHERE u.role != 'ADMIN'
                GROUP BY u.id
                ORDER BY u.created_at DESC
            """
            
            results = db_manager.execute_query(query)
            
            report_data = []
            for row in results:
                report_data.append({
                    'user_id': str(row[0]),
                    'email': row[1],
                    'name': row[2],
                    'role': row[3],
                    'is_active': row[4],
                    'created_at': row[5].isoformat() if row[5] else None,
                    'last_login_at': row[6].isoformat() if row[6] else None,
                    'sessions_sent': row[7] or 0,
                    'sessions_received': row[8] or 0,
                    'files_uploaded': row[9] or 0
                })
            
            if format_type == 'csv':
                import csv
                from io import StringIO
                
                output = StringIO()
                if report_data:
                    writer = csv.DictWriter(output, fieldnames=report_data[0].keys())
                    writer.writeheader()
                    writer.writerows(report_data)
                
                return output.getvalue(), None
            else:
                return report_data, None
            
        except Exception as e:
            import traceback
            tb = traceback.format_exc()
            error_msg = f"Failed to generate user report: {str(e)}\n{tb}"
            return None, error_msg
    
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
