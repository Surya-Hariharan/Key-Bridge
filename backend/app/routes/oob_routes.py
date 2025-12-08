from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from ..schemas.token_schema import TokenVerifyRequest, TokenVerifyResponse
from ..dependencies.database import get_db
from ..services.signing_service import SigningService
from ..storage.models import OOBToken
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from datetime import datetime, timezone
import json
from jose import jws

router = APIRouter()


@router.post("/verify", response_model=TokenVerifyResponse)
def verify(req: TokenVerifyRequest, db: Session = Depends(get_db)):
    try:
        tok = db.execute(select(OOBToken).where(OOBToken.id == req.token_id)).scalar_one_or_none()
        if not tok:
            return TokenVerifyResponse(token_id=req.token_id, valid=False, reason="not_found")
        if tok.used_at is not None:
            return TokenVerifyResponse(token_id=req.token_id, valid=False, reason="used")
        # Verify signature and decrypt envelope to recover S_B
        # Resolve public key by kid; for now, read from /secrets
        headers = jws.get_unverified_headers(tok.token_blob)
        kid = headers.get("kid")
        pub_path = f"./secrets/signing-{kid}.pub.pem"
        try:
            with open(pub_path, "rb") as f:
                public_pem = f.read()
            payload = SigningService.verify(tok.token_blob, public_pem)
        except FileNotFoundError:
            return TokenVerifyResponse(token_id=str(tok.id), valid=False, reason="key_not_found")
        # Expiry check
        now = datetime.now(timezone.utc)
        try:
            exp = datetime.fromisoformat(payload["expiry_at"])  # expecting UTC ISO
        except Exception:
            exp = tok.expiry_at or now
        if now > exp:
            return TokenVerifyResponse(token_id=str(tok.id), valid=False, reason="expired")
        # Decrypt S_B using stored envelope key
        key = bytes.fromhex(tok.envelope_key)
        nonce = bytes.fromhex(payload["nonce"])
        ct = bytes.fromhex(payload["s_b_ciphertext"])
        aes = AESGCM(key)
        try:
            s_b = aes.decrypt(nonce, ct, associated_data=None)
        except Exception:
            return TokenVerifyResponse(token_id=str(tok.id), valid=False, reason="decrypt_error")
        # Mark used
        db.execute(update(OOBToken).where(OOBToken.id == tok.id).values(used_at=now))
        db.commit()
        return TokenVerifyResponse(token_id=str(tok.id), valid=True)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/status")
def status(token_id: str, db: Session = Depends(get_db)):
    tok = db.execute(select(OOBToken).where(OOBToken.id == token_id)).scalar_one_or_none()
    if not tok:
        raise HTTPException(status_code=404, detail="not_found")
    return {"token_id": token_id, "delivered_at": tok.delivered_at, "used_at": tok.used_at}

@router.post("/revoke")
def revoke(token_id: str, db: Session = Depends(get_db)):
    tok = db.execute(select(OOBToken).where(OOBToken.id == token_id)).scalar_one_or_none()
    if not tok:
        raise HTTPException(status_code=404, detail="not_found")
    db.execute(update(OOBToken).where(OOBToken.id == tok.id).values(revoked=True))
    db.commit()
    return {"token_id": token_id, "revoked": True}
