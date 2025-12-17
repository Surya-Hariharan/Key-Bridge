"""
Scheduler for periodic cleanup and maintenance tasks
Runs background jobs for session expiry and file cleanup
"""

import structlog
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime, timezone

from ..services.cleanup_service import CleanupService

logger = structlog.get_logger(__name__)


class MaintenanceScheduler:
    """
    Background scheduler for maintenance tasks.
    
    Jobs:
    - Session expiry check (every 15 minutes)
    - File cleanup (every hour)
    - Full cleanup (daily at 3 AM)
    """
    
    def __init__(self):
        self.scheduler = BackgroundScheduler(timezone='UTC')
        self._jobs_registered = False
    
    def register_jobs(self):
        """Register all scheduled maintenance jobs."""
        if self._jobs_registered:
            logger.warning("Scheduler jobs already registered")
            return
        
        # Job 1: Expire old sessions (every 15 minutes)
        self.scheduler.add_job(
            func=self._expire_sessions_job,
            trigger=IntervalTrigger(minutes=15),
            id='expire_sessions',
            name='Expire old sessions',
            replace_existing=True
        )
        
        # Job 2: Cleanup expired files (every hour)
        self.scheduler.add_job(
            func=self._cleanup_files_job,
            trigger=IntervalTrigger(hours=1),
            id='cleanup_files',
            name='Cleanup expired files',
            replace_existing=True
        )
        
        # Job 3: Full cleanup (daily at 3 AM UTC)
        self.scheduler.add_job(
            func=self._full_cleanup_job,
            trigger='cron',
            hour=3,
            minute=0,
            id='full_cleanup',
            name='Full cleanup routine',
            replace_existing=True
        )
        
        self._jobs_registered = True
        logger.info(
            "Maintenance jobs registered",
            jobs=['expire_sessions', 'cleanup_files', 'full_cleanup']
        )
    
    def start(self):
        """Start the scheduler."""
        if not self._jobs_registered:
            self.register_jobs()
        
        self.scheduler.start()
        logger.info(
            "Maintenance scheduler started",
            next_run_time=self.scheduler.get_jobs()[0].next_run_time if self.scheduler.get_jobs() else None
        )
    
    def shutdown(self):
        """Shutdown the scheduler."""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=True)
            logger.info("Maintenance scheduler stopped")
    
    @staticmethod
    def _expire_sessions_job():
        """Job: Expire old sessions."""
        try:
            logger.info("Running scheduled task: expire_sessions")
            count = CleanupService.expire_old_sessions()
            logger.info(
                "Scheduled task completed: expire_sessions",
                sessions_expired=count
            )
        except Exception as e:
            logger.error(
                "Scheduled task failed: expire_sessions",
                error=str(e)
            )
    
    @staticmethod
    def _cleanup_files_job():
        """Job: Cleanup expired files."""
        try:
            logger.info("Running scheduled task: cleanup_files")
            stats = CleanupService.cleanup_expired_files()
            logger.info(
                "Scheduled task completed: cleanup_files",
                files_deleted=stats['files_deleted'],
                bytes_freed=stats['bytes_freed']
            )
        except Exception as e:
            logger.error(
                "Scheduled task failed: cleanup_files",
                error=str(e)
            )
    
    @staticmethod
    def _full_cleanup_job():
        """Job: Full cleanup routine."""
        try:
            logger.info("Running scheduled task: full_cleanup")
            summary = CleanupService.full_cleanup()
            logger.info(
                "Scheduled task completed: full_cleanup",
                summary=summary
            )
        except Exception as e:
            logger.error(
                "Scheduled task failed: full_cleanup",
                error=str(e)
            )


# Global scheduler instance
_scheduler = None


def get_scheduler() -> MaintenanceScheduler:
    """Get the global scheduler instance."""
    global _scheduler
    if _scheduler is None:
        _scheduler = MaintenanceScheduler()
    return _scheduler


def start_scheduler():
    """Start the maintenance scheduler."""
    scheduler = get_scheduler()
    scheduler.start()
    return scheduler


def stop_scheduler():
    """Stop the maintenance scheduler."""
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown()
        _scheduler = None
