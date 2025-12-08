from datetime import datetime, timezone, timedelta
from typing import Tuple, Dict, Any
from jose import jws
from pathlib import Path
import json


class TokenValidator:
    def __init__(self, secrets_dir: str = "./secrets"):
        self.secrets_dir = Path(secrets_dir)

    def verify_and_extract(self, token_blob: str) -> Tuple[bool, str | None, Dict[str, Any] | None]:
        try:
            headers = jws.get_unverified_headers(token_blob)
            kid = headers.get("kid")
            if not kid:
                return False, "missing_kid", None
            pub_path = self.secrets_dir / f"signing-{kid}.pub.pem"
            if not pub_path.exists():
                return False, "key_not_found", None
            with pub_path.open("rb") as f:
                public_pem = f.read()
            payload_str = jws.verify(token_blob, public_pem, algorithms=["ES256"])
            payload = json.loads(payload_str)
        except Exception:
            return False, "signature_invalid", None

        # Expiry check
        try:
            exp = datetime.fromisoformat(payload["expiry_at"]).astimezone(timezone.utc)
        except Exception:
            return False, "invalid_expiry", None
        if datetime.now(timezone.utc) > exp:
            return False, "expired", None
        return True, None, payload

    def issue_reconstruction_token(self, session_id: str, user_id: str) -> str:
        # Placeholder JWT creation (could use python-jose JWT with short TTL and single-use semantics)
        # In production, sign with server key and include claims: session_id, sub=user_id, iat, exp
        now = datetime.now(timezone.utc)
        exp = now + timedelta(minutes=5)
        return json.dumps({
            "session_id": session_id,
            "sub": user_id,
            "issued_at": now.isoformat(),
            "expiry_at": exp.isoformat(),
        })
import jwt
from typing import Optional

def validate_token(token: str, secret: str) -> Optional[dict]:
    try:
        return jwt.decode(token, secret, algorithms=["HS256"])  # Placeholder
    except Exception:
        return None
