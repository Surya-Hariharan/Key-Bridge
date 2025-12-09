from pydantic import BaseModel
from typing import Optional

class TokenCreateResponse(BaseModel):
    token_id: str
    signed_blob: str
    issued_at: str
    expiry_at: str

class TokenVerifyRequest(BaseModel):
    token_id: str
    token_blob: Optional[str] = None

class TokenVerifyResponse(BaseModel):
    token_id: str
    valid: bool
    reason: Optional[str] = None
