"""Read-only access to the optional InterceptX telemetry service."""
import requests

from app.settings import settings


def _read(path):
    if not settings.INTERCEPTX_ENABLED:
        return None
    headers = {}
    if settings.INTERCEPTX_TOKEN:
        headers["Authorization"] = f"Bearer {settings.INTERCEPTX_TOKEN}"
    try:
        response = requests.get(
            settings.INTERCEPTX_URL.rstrip("/") + path,
            headers=headers, timeout=settings.INTERCEPTX_TIMEOUT, allow_redirects=False,
        )
        if response.status_code == 200:
            return response.json()
    except (requests.RequestException, ValueError):
        pass
    return None


def health_check():
    if not settings.INTERCEPTX_ENABLED:
        return {"status": "disabled"}
    return {"status": "healthy" if isinstance(_read("/health"), dict) else "unavailable"}


def get_all_sessions():
    data = _read("/api/v1/sessions")
    return data if isinstance(data, list) else None


def check_session(session_id):
    data = _read(f"/api/v1/sessions/{session_id}")
    return data if isinstance(data, dict) else None


def get_stats():
    data = _read("/api/v1/sessions/stats")
    return data if isinstance(data, dict) else None
