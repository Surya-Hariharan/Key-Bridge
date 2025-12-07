from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..dependencies.database import get_db, init_db
from ..dependencies.redis_client import get_redis
from redis import Redis
from ..services.token_service import create_oob_token
from ..services.crypto_service import generate_ephemeral_keys, compute_shared_secret, derive_keys
from ..storage.models import DHSession

router = APIRouter(prefix="/dh", tags=["Diffie-Hellman"])


class DHInitRequest(BaseModel):
    client_public_key: str


class DHInitResponse(BaseModel):
    session_id: str
    server_public_key: str


class DHCompleteRequest(BaseModel):
    session_id: str
    recipient_email: str


class DHCompleteResponse(BaseModel):
    vrh_tag: str
    s_a_enc_ref: str


@router.post("/initiate", response_model=DHInitResponse)
def initiate_dh(req: DHInitRequest, db: Session = Depends(get_db)):
    init_db()
    s_priv, s_pub = generate_ephemeral_keys()
    sess = DHSession(client_public_key=req.client_public_key, server_public_key=s_pub, server_private_key=s_priv, status="INITIATED")
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return DHInitResponse(session_id=str(sess.id), server_public_key=s_pub)


@router.post("/complete", response_model=DHCompleteResponse)
def complete_dh(req: DHCompleteRequest, db: Session = Depends(get_db), redis: Redis = Depends(get_redis)):
    sess = db.query(DHSession).filter(DHSession.id == int(req.session_id)).one_or_none()
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    shared = compute_shared_secret(sess.server_private_key, sess.client_public_key)
    s_a, s_b = derive_keys(shared)
    sess.status = "COMPLETED"
    sess.vrh_tag = s_b[:32]
    sess.s_a_enc_ref = s_a[:32]
    db.add(sess)
    db.commit()
    # Create OOB token and enqueue for delivery
    token = create_oob_token(db, recipient=req.recipient_email, dh_session_id=sess.id)
    redis.lpush("email_queue", token)
    return DHCompleteResponse(vrh_tag=sess.vrh_tag, s_a_enc_ref=sess.s_a_enc_ref)
from fastapi import APIRouter, Depends, HTTPException
from ..schemas.dh_schema import DHInitRequest, DHInitResponse, DHCompleteRequest, DHCompleteResponse
from ..dependencies.database import get_db
from ..dependencies.redis_client import get_redis

router = APIRouter()

@router.post("/initiate", response_model=DHInitResponse)
def initiate(req: DHInitRequest, db=Depends(get_db), r=Depends(get_redis)):
    try:
        # Placeholder: create session, compute B_pub and vrh_tag
        return DHInitResponse(session_id="sess-123", B_pub="B_pub", vrh_tag="vrh", expiry_ts=0)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/complete", response_model=DHCompleteResponse)
def complete(req: DHCompleteRequest, db=Depends(get_db)):
    try:
        # Placeholder: compute shared secret and finalize session
        return DHCompleteResponse(session_id=req.session_id, vrh_tag="vrh", expiry_ts=0)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
