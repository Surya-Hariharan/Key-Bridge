from pydantic import BaseModel

class DHKeyRequest(BaseModel):
    peer_public_key: str
    info: str = ""
