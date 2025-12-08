import json
from pathlib import Path
from typing import Any, Dict
from jose import jws
from jose.constants import Algorithms


class SigningService:
    def __init__(self, secrets_dir: str, active_kid: str):
        self.secrets_dir = Path(secrets_dir)
        self.active_kid = active_kid
        self.private_key_path = self.secrets_dir / f"signing-{active_kid}.pem"
        self.public_key_path = self.secrets_dir / f"signing-{active_kid}.pub.pem"
        if not self.private_key_path.exists():
            raise FileNotFoundError(f"Missing private key: {self.private_key_path}")

    def sign_payload(self, payload: Dict[str, Any]) -> str:
        headers = {"alg": Algorithms.ES256, "kid": self.active_kid, "typ": "JWS"}
        with self.private_key_path.open("rb") as f:
            priv = f.read()
        compact = jws.sign(json.dumps(payload), priv, algorithm=Algorithms.ES256, headers=headers)
        return compact

    @staticmethod
    def verify(compact_jws: str, public_key_pem: bytes) -> Dict[str, Any]:
        data = jws.verify(compact_jws, public_key_pem, algorithms=[Algorithms.ES256])
        return json.loads(data)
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
