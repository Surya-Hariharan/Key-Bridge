import os
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from jose import JWTError, jwt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from ..config.settings import settings


# JWT token functions for user authentication
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token
    
    Args:
        data: Dictionary to encode in JWT (should include 'sub' for user_id)
        expires_delta: Optional custom expiration time
        
    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(hours=1)
    
    to_encode.update({"exp": expire, "iat": datetime.now(timezone.utc)})
    
    # Use JWT_SECRET from settings, fallback to generated secret
    secret = settings.JWT_SECRET or "dev-secret-change-in-production"
    encoded_jwt = jwt.encode(to_encode, secret, algorithm="HS256")
    return encoded_jwt


def decode_access_token(token: str) -> Dict[str, Any]:
    """
    Decode and verify a JWT access token
    
    Args:
        token: JWT token string
        
    Returns:
        Decoded token payload
        
    Raises:
        JWTError: If token is invalid or expired
    """
    secret = settings.JWT_SECRET or "dev-secret-change-in-production"
    payload = jwt.decode(token, secret, algorithms=["HS256"])
    return payload


class TokenService:
    def __init__(self, default_ttl_minutes: int = 15):
        self.default_ttl = default_ttl_minutes

    def encrypt_s_b(self, s_b: bytes) -> Dict[str, Any]:
        key = AESGCM.generate_key(bit_length=256)
        aesgcm = AESGCM(key)
        nonce = secrets.token_bytes(12)
        ct = aesgcm.encrypt(nonce, s_b, associated_data=None)
        return {"ciphertext": ct.hex(), "nonce": nonce.hex(), "envelope_key": key.hex()}

    def assemble_payload(self, token_id: str, dh_session_id: str, recipient_email: str, s_b_ct: Dict[str, Any], kid: str, usage_policy: str = "single-use", version: str = "v1") -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        exp = now + timedelta(minutes=self.default_ttl)
        payload = {
            "token_id": token_id,
            "dh_session_id": dh_session_id,
            "recipient_email": recipient_email,
            "issued_at": now.isoformat(),
            "expiry_at": exp.isoformat(),
            "s_b_ciphertext": s_b_ct["ciphertext"],
            "nonce": s_b_ct["nonce"],
            "usage_policy": usage_policy,
            "version": version,
            "kid": kid,
        }
        return payload
import base64
import os
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from ..storage.models import OOBToken


def create_oob_token(db: Session, recipient: str, dh_session_id: int, ttl_seconds: int = 900) -> str:
    raw = os.urandom(32)
    token = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    expires = datetime.utcnow() + timedelta(seconds=ttl_seconds)
    rec = OOBToken(recipient_email=recipient, dh_session_id=dh_session_id, token=token, expires_at=expires)
    db.add(rec)
    db.commit()
    return token


def verify_oob_token(db: Session, token: str) -> tuple[bool, str | None, int | None]:
    row = db.query(OOBToken).filter(OOBToken.token == token).one_or_none()
    if not row:
        return False, "not_found", None
    if row.used_at is not None:
        return False, "used", None
    if row.expires_at and row.expires_at < datetime.utcnow():
        return False, "expired", None
    row.used_at = datetime.utcnow()
    db.add(row)
    db.commit()
    return True, None, row.dh_session_id
from datetime import datetime, timedelta, timezone
import uuid
from sqlalchemy.orm import Session
from ..storage.models import OOBToken
from ..exceptions.general_exceptions import TokenUsedError
from ..exceptions.auth_exceptions import TokenExpiredError
from ..config.settings import settings

def create_oob_token(db: Session, dh_session_id: uuid.UUID, recipient_email: str, signed_blob: str, signature_kid: str) -> OOBToken:
    now = datetime.now(timezone.utc)
    expiry = now + timedelta(seconds=settings.TOKEN_EXPIRY_SECONDS)
    token = OOBToken(
        id=uuid.uuid4(),
        dh_session_id=dh_session_id,
        token_blob=signed_blob,
        recipient_email=recipient_email,
        issued_at=now,
        expiry_at=expiry,
        revoked=False,
        signature_kid=signature_kid,
    )
    db.add(token)
    db.commit()
    return token

def mark_delivered(db: Session, token_id: uuid.UUID):
    token = db.get(OOBToken, token_id)
    if token:
        token.delivered_at = datetime.now(timezone.utc)
        db.commit()

def use_token(db: Session, token_id: uuid.UUID):
    token = db.get(OOBToken, token_id)
    if not token:
        return None
    now = datetime.now(timezone.utc)
    if token.revoked or token.used_at:
        raise TokenUsedError()
    if token.expiry_at and token.expiry_at < now:
        raise TokenExpiredError()
    token.used_at = now
    token.revoked = True
    db.commit()
    return token
