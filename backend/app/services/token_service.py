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
