from pydantic import BaseModel, Field
from typing import Optional


class DHInitRequest(BaseModel):
    # Note: File is handled as multipart/form-data, not in JSON body
    recipient_email: str = Field(..., description="Recipient's email address")
    expiry_seconds: Optional[int] = Field(3600, description="Session expiry in seconds (default 1 hour)")


class DHInitResponse(BaseModel):
    session_id: str
    server_pub: str  # A_pub (initiator's ephemeral public key)
    params: dict  # {p_bits: int, curve: str}
    vrh_tag: Optional[str] = None
    status: str
    created_at: str
    expires_at: str
    file_id: Optional[str] = None


class DHCompleteRequest(BaseModel):
    session_id: str
    client_pub: str  # B_pub (responder's public key)


class DHCompleteResponse(BaseModel):
    token_id: str
    status: str
    vrh_tag: str
    session_id: str
