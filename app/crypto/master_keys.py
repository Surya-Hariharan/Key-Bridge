"""Resolve the current or a retained server master key by ID."""

from app.settings import settings


def get_master_key(key_id=None):
    if key_id is None or key_id == settings.MASTER_KEY_ID:
        value = settings.MASTER_KEY
    else:
        value = settings.PREVIOUS_MASTER_KEYS.get(key_id)
    return bytes.fromhex(value) if value else None
