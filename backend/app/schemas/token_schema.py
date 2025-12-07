from pydantic import BaseModel

class OOBTokenRequest(BaseModel):
    recipient: str
    email: str

class SignedTokenVerificationInput(BaseModel):
    token: str
    signature: str
