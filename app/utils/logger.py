from loguru import logger as _logger
import json

def redact(value: str) -> str:
	if not value:
		return value
	return "[REDACTED]"

def log_event(event: str, **kwargs):
	payload = {"event": event, **kwargs}
	_logger.bind().info(json.dumps(payload))

def audit(event: str, token_id: str | None = None, dh_session_id: str | None = None, recipient_email: str | None = None, outcome: str | None = None, reason: str | None = None):
	payload = {
		"event": event,
		"token_id": token_id,
		"dh_session_id": dh_session_id,
		"recipient_email": recipient_email,
		"outcome": outcome,
		"reason": reason,
	}
	_logger.info(json.dumps(payload))

logger = _logger
