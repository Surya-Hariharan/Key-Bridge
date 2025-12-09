"""
Celery application instance
"""

from . import celery_app

# This makes the celery app available for imports
__all__ = ["celery_app"]