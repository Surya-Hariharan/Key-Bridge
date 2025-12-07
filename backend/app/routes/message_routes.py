from fastapi import APIRouter

router = APIRouter()

@router.post("/encrypt")
def encrypt_message():
    return {"message": "placeholder"}

@router.post("/decrypt")
def decrypt_message():
    return {"message": "placeholder"}
