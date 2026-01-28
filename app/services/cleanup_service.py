"""
Cleanup service for expired files and sessions
Automatically removes expired resources to maintain storage hygiene
"""

import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List
import structlog

from ..database import db_manager

logger = structlog.get_logger(__name__)


class CleanupService:
    """
    Service for cleaning up expired files and sessions.
    
    Handles:
    - Deleting expired encrypted files from disk
    - Removing expired session data
    - Cleaning up orphaned key fragments
    - Maintaining storage efficiency
    """
    
    @staticmethod
    def cleanup_expired_files() -> Dict[str, int]:
        """
        Delete encrypted files for expired sessions.
        
        Returns:
            dict: {
                'sessions_checked': int,
                'files_deleted': int,
                'bytes_freed': int,
                'errors': int
            }
        """
        stats = {
            'sessions_checked': 0,
            'files_deleted': 0,
            'bytes_freed': 0,
            'errors': 0
        }
        
        try:
            with db_manager.get_cursor() as cursor:
                # Get expired sessions with files
                cursor.execute(
                    """
                    SELECT DISTINCT s.session_id, ef.file_path, ef.encrypted_size_bytes
                    FROM sessions s
                    INNER JOIN encrypted_files ef ON s.session_id = ef.session_id
                    WHERE s.status = 'EXPIRED'
                    OR (s.expires_at < NOW() AND s.status NOT IN ('COMPLETED', 'EXPIRED'))
                    """
                )
                
                expired_files = cursor.fetchall()
                stats['sessions_checked'] = len(expired_files)
                
                logger.info(
                    "Found expired files to clean",
                    count=stats['sessions_checked']
                )
                
                for row in expired_files:
                    session_id = row['session_id']
                    file_path = row['file_path']
                    file_size = row['encrypted_size_bytes']
                    
                    try:
                        # Construct full path
                        full_path = Path('data/encrypted_messages') / file_path
                        
                        if full_path.exists():
                            # Delete file
                            full_path.unlink()
                            stats['files_deleted'] += 1
                            stats['bytes_freed'] += file_size
                            
                            logger.info(
                                "Deleted expired file",
                                session_id=session_id,
                                file_path=str(file_path),
                                size_bytes=file_size
                            )
                        
                        # Mark file as deleted in DB
                        cursor.execute(
                            """
                            UPDATE encrypted_files
                            SET is_deleted = TRUE,
                                deleted_at = %s
                            WHERE session_id = %s
                            """,
                            (datetime.now(timezone.utc), session_id)
                        )
                        
                        # Update session status if not already expired
                        cursor.execute(
                            """
                            UPDATE sessions
                            SET status = 'EXPIRED'
                            WHERE session_id = %s
                            AND status NOT IN ('COMPLETED', 'EXPIRED')
                            """,
                            (session_id,)
                        )
                        
                    except Exception as e:
                        stats['errors'] += 1
                        logger.error(
                            "Failed to delete file",
                            session_id=session_id,
                            file_path=str(file_path),
                            error=str(e)
                        )
            
            logger.info(
                "File cleanup completed",
                stats=stats
            )
            
            return stats
            
        except Exception as e:
            logger.error("File cleanup failed", error=str(e))
            stats['errors'] += 1
            return stats
    
    @staticmethod
    def cleanup_empty_session_directories() -> int:
        """
        Remove empty session directories from encrypted_messages.
        
        Returns:
            int: Number of directories removed
        """
        removed_count = 0
        
        try:
            base_path = Path('data/encrypted_messages')
            
            if not base_path.exists():
                return 0
            
            # Iterate through session directories
            for session_dir in base_path.iterdir():
                if session_dir.is_dir():
                    # Check if empty
                    if not any(session_dir.iterdir()):
                        try:
                            session_dir.rmdir()
                            removed_count += 1
                            logger.debug(
                                "Removed empty session directory",
                                path=str(session_dir)
                            )
                        except Exception as e:
                            logger.error(
                                "Failed to remove empty directory",
                                path=str(session_dir),
                                error=str(e)
                            )
            
            logger.info(
                "Empty directory cleanup completed",
                removed_count=removed_count
            )
            
            return removed_count
            
        except Exception as e:
            logger.error("Directory cleanup failed", error=str(e))
            return removed_count
    
    @staticmethod
    def expire_old_sessions() -> int:
        """
        Mark expired sessions as EXPIRED using database function.
        
        Returns:
            int: Number of sessions expired
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute("SELECT expire_old_sessions()")
                result = cursor.fetchone()
                
                expired_count = result['expire_old_sessions'] if result else 0
                
                logger.info(
                    "Sessions expired",
                    count=expired_count
                )
                
                return expired_count
                
        except Exception as e:
            logger.error("Session expiry failed", error=str(e))
            return 0
    
    @staticmethod
    def cleanup_expired_key_fragments() -> int:
        """
        Mark expired key fragments as expired in database.
        
        Returns:
            int: Number of key fragments expired
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE key_fragments
                    SET is_expired = TRUE
                    WHERE expires_at < NOW()
                    AND is_expired = FALSE
                    """
                )
                
                expired_count = cursor.rowcount
                
                logger.info(
                    "Key fragments expired",
                    count=expired_count
                )
                
                return expired_count
                
        except Exception as e:
            logger.error("Key fragment cleanup failed", error=str(e))
            return 0
    
    @staticmethod
    def cleanup_expired_pending_registrations() -> int:
        """
        Delete expired pending registrations using database function.
        
        Returns:
            int: Number of pending registrations deleted
        """
        try:
            with db_manager.get_cursor() as cursor:
                cursor.execute("SELECT cleanup_expired_pending_registrations()")
                result = cursor.fetchone()
                
                deleted_count = result['cleanup_expired_pending_registrations'] if result else 0
                
                logger.info(
                    "Expired pending registrations cleaned up",
                    count=deleted_count
                )
                
                return deleted_count
                
        except Exception as e:
            logger.error("Pending registration cleanup failed", error=str(e))
            return 0
    
    @staticmethod
    def full_cleanup() -> Dict[str, int]:
        """
        Run complete cleanup routine.
        
        Returns:
            dict: Summary of all cleanup operations
        """
        logger.info("Starting full cleanup routine")
        
        summary = {
            'started_at': datetime.now(timezone.utc).isoformat(),
            'sessions_expired': 0,
            'key_fragments_expired': 0,
            'pending_registrations_deleted': 0,
            'files_deleted': 0,
            'bytes_freed': 0,
            'directories_removed': 0,
            'errors': 0
        }
        
        try:
            # Step 1: Expire old sessions
            summary['sessions_expired'] = CleanupService.expire_old_sessions()
            
            # Step 2: Expire key fragments
            summary['key_fragments_expired'] = CleanupService.cleanup_expired_key_fragments()
            
            # Step 3: Cleanup expired pending registrations
            summary['pending_registrations_deleted'] = CleanupService.cleanup_expired_pending_registrations()
            
            # Step 4: Delete expired files
            file_stats = CleanupService.cleanup_expired_files()
            summary['files_deleted'] = file_stats['files_deleted']
            summary['bytes_freed'] = file_stats['bytes_freed']
            summary['errors'] += file_stats['errors']
            
            # Step 5: Remove empty directories
            summary['directories_removed'] = CleanupService.cleanup_empty_session_directories()
            
            summary['completed_at'] = datetime.now(timezone.utc).isoformat()
            
            logger.info(
                "Full cleanup completed",
                summary=summary
            )
            
            return summary
            
        except Exception as e:
            logger.error("Full cleanup failed", error=str(e))
            summary['errors'] += 1
            summary['completed_at'] = datetime.now(timezone.utc).isoformat()
            return summary
