from pydantic import BaseModel
from typing import Optional

class DHInitRequest(BaseModel):
    p: str
    g: str
    A_pub: str
    session_id: Optional[str] = None
    expiry_ts: Optional[int] = None

class DHInitResponse(BaseModel):
    session_id: str
    B_pub: str
    vrh_tag: str
    expiry_ts: int

class DHCompleteRequest(BaseModel):
    session_id: str
    client_pub: str

class DHCompleteResponse(BaseModel):
    session_id: str
    vrh_tag: str
    expiry_ts: int
