from fastapi import HTTPException

class MissingParameterError(Exception):
    code = 400
    message = "Missing parameter"

class TokenUsedError(Exception):
    code = 400
    message = "Token already used"

def to_http(exc: Exception, debug_id: str | None = None) -> HTTPException:
    status = getattr(exc, "code", 400)
    msg = getattr(exc, "message", str(exc))
    return HTTPException(status_code=status, detail={"error_code": exc.__class__.__name__, "message": msg, "debug_id": debug_id})
