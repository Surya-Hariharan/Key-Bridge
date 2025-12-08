from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session
from ..schemas.dh_schema import DHInitRequest, DHInitResponse, DHCompleteRequest, DHCompleteResponse
from ..dependencies.database import get_db
from ..storage.models import DHSession
from ..storage.models import OOBToken
from src.dh.dh_keygen import generate_private, compute_public
from src.dh.dh_exchange import compute_shared_secret
from src.dh.dh_kdf import derive_key_and_split
from src.vrh.vrh import vrh_hex
from ..services.token_service import TokenService
from ..services.signing_service import SigningService

router = APIRouter()


@router.post("/initiate", response_model=DHInitResponse)
def initiate(req: DHInitRequest, db: Session = Depends(get_db)):
    try:
        # Generate server ephemeral DH and create session
        s_priv = generate_private()
        s_pub = compute_public(s_priv)
        # Derive VRH tag using concatenated pubs and deterministic seed (session later)
        # Seed placeholder: use server pub for determinism prior to persisting
        s_pub_bytes = s_pub if isinstance(s_pub, (bytes, bytearray)) else str(s_pub).encode()
        a_pub_bytes = req.A_pub.encode()
        vrh = vrh_hex(s_pub_bytes, a_pub_bytes, seed=s_pub_bytes, rounds=(8, 16))
        # Persist session
        # Note: schemas expect fields B_pub and vrh_tag
        # Using minimal insert due to declarative model definitions
        session_row = DHSession(
            initiator_id=None,
            responder_id=None,
            initiator_pub=req.A_pub,
            responder_pub=s_pub_bytes.decode() if isinstance(s_pub_bytes, bytes) else s_pub,
            vrh_tag=vrh,
            s_a_enc_ref=None,
            created_at=None,
            expires_at=None,
            status="pending",
        )
        db.add(session_row)
        db.commit()
        db.refresh(session_row)
        return DHInitResponse(session_id=str(session_row.id), B_pub=session_row.responder_pub, vrh_tag=vrh, expiry_ts=0)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/complete", response_model=DHCompleteResponse)
def complete(req: DHCompleteRequest, db: Session = Depends(get_db)):
    try:
        sess = db.execute(select(DHSession).where(DHSession.id == req.session_id)).scalar_one_or_none()
        if not sess:
            raise HTTPException(status_code=404, detail="Session not found")
        # Compute shared secret and derive S_A/S_B
        shared = compute_shared_secret(sess.responder_pub.encode(), req.client_pub.encode())
        k, s_a, s_b = derive_key_and_split(shared, context=str(sess.id))
        # Update session with status and s_a reference (placeholder)
        db.execute(
            update(DHSession)
            .where(DHSession.id == sess.id)
            .values(status="complete", s_a_enc_ref=s_a.hex())
        )
        db.commit()
        # Create and persist OOB token for s_b
        ts = TokenService()
        signing = SigningService(secrets_dir="./secrets", active_kid="v1")
        s_b_ct = ts.encrypt_s_b(s_b)
        payload = ts.assemble_payload(token_id=str(sess.id), dh_session_id=str(sess.id), recipient_email="", s_b_ct=s_b_ct, kid="v1")
        signed = signing.sign_payload(payload)
        # Persist OOBToken with signed blob and envelope key
        from uuid import uuid4
        from datetime import datetime, timezone
        token_id = uuid4()
        issued_at = datetime.now(timezone.utc)
        # Align DB expiry with payload expiry
        try:
            payload_exp = payload["expiry_at"]
            expiry_at = datetime.fromisoformat(payload_exp)
        except Exception:
            expiry_at = issued_at
        token_row = OOBToken(
            id=token_id,
            dh_session_id=sess.id,
            token_blob=signed,
            envelope_key=s_b_ct["envelope_key"],
            recipient_email=req.client_pub if hasattr(req, "recipient_email") is False else getattr(req, "recipient_email"),
            issued_at=issued_at,
            expiry_at=expiry_at,
            signature_kid="v1",
        )
        db.add(token_row)
        db.commit()
        return DHCompleteResponse(session_id=str(sess.id), vrh_tag=sess.vrh_tag or "", expiry_ts=0)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
