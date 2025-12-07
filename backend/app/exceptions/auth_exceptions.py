from fastapi import HTTPException

class AuthError(Exception):
    code = 401
    message = "Authentication error"

class TokenExpiredError(Exception):
    code = 410
    message = "Token expired"

class UnauthorizedAccessError(Exception):
    code = 403
    message = "Unauthorized access"

def to_http(exc: Exception, debug_id: str | None = None) -> HTTPException:
    status = getattr(exc, "code", 400)
    msg = getattr(exc, "message", str(exc))
    return HTTPException(status_code=status, detail={"error_code": exc.__class__.__name__, "message": msg, "debug_id": debug_id})
