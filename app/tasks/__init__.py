"""
Celery configuration and task definitions
"""

import os
import asyncio
from celery import Celery
from celery.schedules import crontab

# Import settings after setting up path
import sys
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from app.config import settings


def make_celery_app() -> Celery:
    """Create and configure Celery application"""
    
    celery_app = Celery(
        "dh_research",
        broker=settings.redis_url,
        backend=settings.redis_url,
        include=[
            "app.tasks.tasks",
            "app.tasks.email_tasks", 
            "app.tasks.agent_tasks",
            "app.tasks.cleanup_tasks"
        ]
    )
    
    # Celery configuration
    celery_app.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
        task_track_started=True,
        task_reject_on_worker_lost=True,
        worker_hijack_root_logger=False,
        worker_log_format="[%(asctime)s: %(levelname)s/%(processName)s] %(message)s",
        worker_task_log_format="[%(asctime)s: %(levelname)s/%(processName)s][%(task_name)s(%(task_id)s)] %(message)s",
        
        # Task routing
        task_routes={
            'app.tasks.email_tasks.*': {'queue': 'email'},
            'app.tasks.agent_tasks.*': {'queue': 'agent'},
            'app.tasks.cleanup_tasks.*': {'queue': 'cleanup'},
        },
        
        # Beat schedule
        beat_schedule={
            'cleanup-expired-sessions': {
                'task': 'app.tasks.cleanup_tasks.cleanup_expired_sessions',
                'schedule': crontab(minute=0),  # Every hour
            },
            'run-agent-risk-assessment': {
                'task': 'app.tasks.agent_tasks.assess_session_risks',
                'schedule': crontab(minute='*/15'),  # Every 15 minutes
            },
            'cleanup-old-audit-logs': {
                'task': 'app.tasks.cleanup_tasks.cleanup_old_audit_logs',
                'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
            },
        },
        
        # Task timeouts
        task_soft_time_limit=300,  # 5 minutes
        task_time_limit=600,       # 10 minutes
        
        # Result configuration
        result_expires=3600,  # 1 hour
        
        # Retry configuration
        task_acks_late=True,
        worker_prefetch_multiplier=1,
    )
    
    return celery_app


# Global Celery app instance
celery_app = make_celery_app()


if __name__ == "__main__":
    celery_app.start()