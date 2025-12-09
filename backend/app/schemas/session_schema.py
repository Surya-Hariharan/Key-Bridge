from pydantic import BaseModel, EmailStr
from typing import Optional
import uuid


class CreateSessionRequest(BaseModel):
    recipient_email: EmailStr
    sender_email: EmailStr


class CreateSessionResponse(BaseModel):
    session_id: str
    initiator_public_key: str
    message: str


class UploadFileRequest(BaseModel):
    session_id: str


class UploadFileResponse(BaseModel):
    file_id: str
    session_id: str
    status: str
    message: str


class JoinSessionRequest(BaseModel):
    session_id: str
    responder_public_key: str


class JoinSessionResponse(BaseModel):
    session_id: str
    status: str
    file_available: bool
    message: str


class DownloadFileRequest(BaseModel):
    session_id: str
    file_id: str
    responder_private_key: str


class SessionInfo(BaseModel):
    session_id: str
    initiator_email: str
    recipient_email: str
    status: str
    initiator_pub: Optional[str]
    responder_pub: Optional[str]
    file_available: bool
    created_at: str
    expires_at: str
