from fastapi import HTTPException

class SignatureInvalidError(Exception):
    code = 400
    message = "Signature invalid"

class VRHMismatchError(Exception):
    code = 400
    message = "VRH tag mismatch"

class DHSessionNotFoundError(Exception):
    code = 404
    message = "DH session not found"

def to_http(exc: Exception, debug_id: str | None = None) -> HTTPException:
    status = getattr(exc, "code", 400)
    msg = getattr(exc, "message", str(exc))
    return HTTPException(status_code=status, detail={"error_code": exc.__class__.__name__, "message": msg, "debug_id": debug_id})
