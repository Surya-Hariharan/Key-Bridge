from fastapi import APIRouter, Depends
from ..dependencies.database import get_db

router = APIRouter()

@router.post("/register")
def register(email: str, password: str, db=Depends(get_db)):
    return {"registered": True}

@router.post("/login")
def login(email: str, password: str, db=Depends(get_db)):
    # Placeholder: issue JWT
    return {"token": "jwt"}
