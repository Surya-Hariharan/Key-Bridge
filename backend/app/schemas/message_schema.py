from pydantic import BaseModel
from typing import Optional

class EncryptRequest(BaseModel):
    session_id: str
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    aad: Optional[str] = None
    expiry_ts: Optional[int] = None
    plaintext_b64: str

class EncryptResponse(BaseModel):
    ciphertext_b64: str
    nonce_b64: str
    tag_b64: str
    expiry_ts: Optional[int] = None

class DecryptRequest(BaseModel):
    session_id: str
    ciphertext_b64: str
    nonce_b64: str
    tag_b64: str
    aad: Optional[str] = None

class DecryptResponse(BaseModel):
    plaintext_b64: str
