from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..dependencies.database import get_db
from ..services.token_service import verify_oob_token

router = APIRouter(prefix="/oob", tags=["Out-of-band"])


class TokenVerifyRequest(BaseModel):
    token: str


class TokenVerifyResponse(BaseModel):
    valid: bool
    reason: str | None = None


@router.post("/verify", response_model=TokenVerifyResponse)
def verify_token(req: TokenVerifyRequest, db: Session = Depends(get_db)):
    ok, reason, _ = verify_oob_token(db, req.token)
    return TokenVerifyResponse(valid=ok, reason=reason)
from fastapi import APIRouter, Depends, HTTPException
from ..schemas.token_schema import TokenVerifyRequest, TokenVerifyResponse
from ..dependencies.database import get_db
from ..dependencies.redis_client import get_redis

router = APIRouter()

@router.post("/verify", response_model=TokenVerifyResponse)
def verify(req: TokenVerifyRequest, db=Depends(get_db), r=Depends(get_redis)):
    try:
        # Placeholder: verify token signature, decrypt s_b, mark used
        return TokenVerifyResponse(token_id=req.token_id, valid=True)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/status")
def status(token_id: str, db=Depends(get_db)):
    return {"token_id": token_id, "status": "pending"}

@router.post("/revoke")
def revoke(token_id: str, db=Depends(get_db)):
    return {"token_id": token_id, "revoked": True}
