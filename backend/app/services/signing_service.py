from jose import jws
from ..dependencies.signer_provider import get_signer
from ..config.settings import settings
from ..exceptions.crypto_exceptions import SignatureInvalidError

def sign_token(payload: dict) -> str:
    signer = get_signer()
    if not signer or not settings.SIGNING_KID:
        raise SignatureInvalidError()
    headers = {"alg": "ES256", "kid": settings.SIGNING_KID}
    # Here we rely on jose to handle ES256 using the private key path in provider once integrated
    try:
        return jws.sign(payload, signer.private_key, algorithm="ES256", headers=headers)
    except Exception:
        raise SignatureInvalidError()

def verify_token(compact_jws: str, public_key) -> dict:
    try:
        return jws.verify(compact_jws, public_key, algorithms=["ES256"])  # returns payload
    except Exception:
        raise SignatureInvalidError()
