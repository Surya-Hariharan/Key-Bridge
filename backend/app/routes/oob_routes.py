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
