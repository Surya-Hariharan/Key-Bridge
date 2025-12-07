from pydantic import BaseModel
from typing import Optional

class EncryptedMessagePayload(BaseModel):
    ciphertext: str
    nonce: str
    tag: str
    aad: Optional[str] = None
