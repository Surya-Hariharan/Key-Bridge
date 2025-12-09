"""
Production OOB Routes with Enhanced Security

Implements:
- POST /api/v1/oob/verify - Verify OOB token, decrypt S_B, issue reconstruction token
- POST /api/v1/reconstruct - Recombine S_A + S_B, decrypt file, stream download
"""

import os
import uuid
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from ..dependencies.database import get_db
from ..storage.models import OOBToken, DHSession, EncryptedFile, AuditLog
from ..services.master_key import MasterKeyService
from ..services.file_storage import FileStorageService
from ..utils.audit import append_audit

# Import crypto_utils
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../..'))
from src.crypto_utils import (
    verify_token_jws,
    decrypt_envelope,
    recombine_key_parts
)

router = APIRouter()

# Configuration
MASTER_KEY_B64 = os.getenv('MASTER_KEY', '').replace('base64:', '')
JWS_PUBLIC_KEY_PATH = os.getenv('JWS_PUBLIC_KEY_PATH', './secrets/signing-v1.pub')
STORAGE_PATH = os.getenv('STORAGE_PATH', './data/encrypted_messages')
RECONSTRUCT_TOKEN_EXPIRY = int(os.getenv('RECONSTRUCT_TOKEN_EXPIRY', 300))  # 5 minutes

# Services
master_key_svc = MasterKeyService(MASTER_KEY_B64) if MASTER_KEY_B64 else None
file_storage = FileStorageService(STORAGE_PATH)

# In-memory store for reconstruction tokens (use Redis in production)
reconstruction_tokens = {}


class VerifyOOBRequest(BaseModel):
    """OOB verification request"""
    link_code: str


class VerifyOOBResponse(BaseModel):
    """OOB verification response"""
    valid: bool
    reason: Optional[str] = None
    reconstruction_token: Optional[str] = None
    session_id: Optional[str] = None
    file_id: Optional[str] = None
    expiry_at: Optional[str] = None


class ReconstructRequest(BaseModel):
    """File reconstruction request"""
    reconstruction_token: str


@router.post("/verify", response_model=VerifyOOBResponse)
async def verify_oob_token(req: VerifyOOBRequest, db: Session = Depends(get_db)):
    """
    Verify OOB token and issue reconstruction token.
    
    Process:
    1. Look up token by link_code
    2. Verify JWS signature with ES256
    3. Check expiry and single-use policy
    4. Decrypt S_B from token envelope
    5. Issue short-lived reconstruction_token
    6. Mark token as used
    
    Returns:
    - valid: True if token is valid
    - reconstruction_token: Short-lived token for /reconstruct
    - session_id: DH session UUID
    - file_id: Encrypted file UUID (if file exists)
    
    Errors:
    - 404: Token not found
    - 410: Token expired or already used
    - 403: Signature verification failed
    
    Audit: oob_verified
    """
    try:
        # Look up token by link_code
        token = db.query(OOBToken).filter(OOBToken.link_code == req.link_code).first()
        
        if not token:
            return VerifyOOBResponse(valid=False, reason="Token not found")
        
        # Check if already used
        if token.used_at is not None:
            return VerifyOOBResponse(valid=False, reason="Token already used (single-use policy)")
        
        # Check expiry
        now = datetime.now(timezone.utc)
        if now > token.expiry_at:
            token.status = 'expired'
            db.commit()
            return VerifyOOBResponse(valid=False, reason="Token expired")
        
        # Verify JWS signature
        try:
            with open(JWS_PUBLIC_KEY_PATH, 'r') as f:
                public_key_pem = f.read()
            
            payload = verify_token_jws(token.token_blob, public_key_pem)
            
            # Validate payload fields
            if payload.get('token_id') != str(token.id):
                raise ValueError("Token ID mismatch")
            
        except Exception as e:
            append_audit(db, 'oob_verify_failed', 'recipient', token.dh_session_id, 
                        {'reason': 'signature_verification_failed', 'error': str(e)})
            return VerifyOOBResponse(valid=False, reason=f"Signature verification failed: {str(e)}")
        
        # Decrypt S_B from envelope
        try:
            s_b_ciphertext = payload['s_b_ciphertext']
            s_b_nonce = payload['s_b_nonce']
            
            # Decrypt using envelope key stored in DB
            s_b = decrypt_envelope(
                ciphertext_hex=s_b_ciphertext,
                nonce=s_b_nonce,
                envelope_key_hex=token.envelope_key
            )
            
        except Exception as e:
            append_audit(db, 'oob_verify_failed', 'recipient', token.dh_session_id,
                        {'reason': 's_b_decryption_failed', 'error': str(e)})
            return VerifyOOBResponse(valid=False, reason=f"S_B decryption failed: {str(e)}")
        
        # Get session details
        session = db.query(DHSession).filter(DHSession.id == token.dh_session_id).first()
        if not session:
            return VerifyOOBResponse(valid=False, reason="Session not found")
        
        # Generate reconstruction token
        recon_token = secrets.token_urlsafe(48)
        recon_expiry = now + timedelta(seconds=RECONSTRUCT_TOKEN_EXPIRY)
        
        # Store reconstruction data (use Redis in production)
        reconstruction_tokens[recon_token] = {
            'session_id': str(session.id),
            's_b': s_b.hex(),
            'file_id': str(session.file_id) if session.file_id else None,
            'expiry_at': recon_expiry,
            'recipient_email': token.recipient_email
        }
        
        # Mark OOB token as used
        token.used_at = now
        token.status = 'used'
        
        # Audit log
        append_audit(db, 'oob_verified', 'recipient', session.id,
                    {'token_id': str(token.id), 'recipient': token.recipient_email})
        
        db.commit()
        
        return VerifyOOBResponse(
            valid=True,
            reconstruction_token=recon_token,
            session_id=str(session.id),
            file_id=str(session.file_id) if session.file_id else None,
            expiry_at=recon_expiry.isoformat()
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"OOB verification failed: {str(e)}")


@router.post("/reconstruct")
async def reconstruct_file(req: ReconstructRequest, db: Session = Depends(get_db)):
    """
    Reconstruct file from S_A + S_B and stream decrypted content.
    
    Process:
    1. Validate reconstruction_token
    2. Retrieve S_B from token
    3. Retrieve S_A from session (decrypt with MASTER_KEY)
    4. Recombine S_A || S_B = K_full
    5. Decrypt file with K_full
    6. Stream file download
    7. Invalidate reconstruction_token
    
    Returns:
    - StreamingResponse with decrypted file
    
    Errors:
    - 401: Invalid or expired reconstruction token
    - 404: File not found
    - 500: Decryption failed
    
    Audit: file_reconstructed
    """
    try:
        # Validate reconstruction token
        recon_data = reconstruction_tokens.get(req.reconstruction_token)
        
        if not recon_data:
            raise HTTPException(status_code=401, detail="Invalid or expired reconstruction token")
        
        # Check expiry
        if datetime.now(timezone.utc) > recon_data['expiry_at']:
            del reconstruction_tokens[req.reconstruction_token]
            raise HTTPException(status_code=401, detail="Reconstruction token expired")
        
        # Get session
        session_id = uuid.UUID(recon_data['session_id'])
        session = db.query(DHSession).filter(DHSession.id == session_id).first()
        
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        
        # Retrieve S_A from session
        if not session.s_a_enc_ref:
            raise HTTPException(status_code=500, detail="S_A not found in session")
        
        try:
            # Parse S_A encrypted ref: "ciphertext|nonce"
            s_a_parts = session.s_a_enc_ref.split('|')
            s_a_ciphertext = s_a_parts[0]
            s_a_nonce = s_a_parts[1]
            
            # Decrypt S_A with MASTER_KEY
            if not master_key_svc:
                raise HTTPException(status_code=500, detail="MASTER_KEY not configured")
            
            s_a = master_key_svc.decrypt(s_a_ciphertext, s_a_nonce)
            
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"S_A decryption failed: {str(e)}")
        
        # Get S_B from reconstruction data
        s_b = bytes.fromhex(recon_data['s_b'])
        
        # Recombine K_full = S_A || S_B
        k_full = recombine_key_parts(s_a, s_b)
        
        # Get encrypted file
        if not session.file_id:
            raise HTTPException(status_code=404, detail="No file associated with session")
        
        enc_file = db.query(EncryptedFile).filter(EncryptedFile.id == session.file_id).first()
        
        if not enc_file:
            raise HTTPException(status_code=404, detail="Encrypted file not found")
        
        # Read encrypted file
        try:
            encrypted_contents = file_storage.read_encrypted_file(enc_file.file_path)
        except Exception as e:
            raise HTTPException(status_code=404, detail=f"File read failed: {str(e)}")
        
        # Decrypt file with K_full
        try:
            decrypted_contents = decrypt_envelope(
                ciphertext_hex=encrypted_contents.hex(),
                nonce=enc_file.aead_nonce,
                envelope_key_hex=k_full.hex()
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"File decryption failed: {str(e)}")
        
        # Update file stats
        enc_file.decrypted_at = datetime.now(timezone.utc)
        enc_file.download_count += 1
        
        # Audit log
        append_audit(db, 'file_reconstructed', 'recipient', session.id,
                    {'file_id': str(enc_file.id), 'recipient': recon_data['recipient_email']})
        
        # Invalidate reconstruction token
        del reconstruction_tokens[req.reconstruction_token]
        
        db.commit()
        
        # Stream file download
        filename = enc_file.aad or 'decrypted_file.bin'
        
        def file_stream():
            yield decrypted_contents
        
        return StreamingResponse(
            file_stream(),
            media_type='application/octet-stream',
            headers={
                'Content-Disposition': f'attachment; filename="{filename}"',
                'Content-Length': str(len(decrypted_contents))
            }
        )
    
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"File reconstruction failed: {str(e)}")

        # Issue short-lived reconstruction token (placeholder)
        recon = validator.issue_reconstruction_token(session_id=str(tok.dh_session_id), user_id="recipient")
        return TokenVerifyResponse(token_id=str(tok.id), valid=True, reason=recon)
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
