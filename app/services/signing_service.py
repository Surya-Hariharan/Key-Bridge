"""
Signing Service for JWT and cryptographic signatures
Pure cryptographic operations - no database dependencies
"""

import json
from pathlib import Path
from typing import Any, Dict
from jose import jws
from jose.constants import Algorithms


class SigningService:
    """
    Service for signing and verifying cryptographic signatures.
    Uses ECDSA (ES256) for JWT signing.
    """
    
    def __init__(self, secrets_dir: str, active_kid: str):
        """
        Initialize signing service with key paths.
        
        Args:
            secrets_dir: Directory containing signing keys
            active_kid: Key ID to use for signing
        """
        self.secrets_dir = Path(secrets_dir)
        self.active_kid = active_kid
        self.private_key_path = self.secrets_dir / f"signing-{active_kid}.pem"
        self.public_key_path = self.secrets_dir / f"signing-{active_kid}.pub.pem"
        
        if not self.private_key_path.exists():
            raise FileNotFoundError(f"Missing private key: {self.private_key_path}")

    def sign_payload(self, payload: Dict[str, Any]) -> str:
        """
        Sign a payload using ES256 algorithm.
        
        Args:
            payload: Dictionary to sign
            
        Returns:
            Compact JWS string
        """
        headers = {
            "alg": Algorithms.ES256,
            "kid": self.active_kid,
            "typ": "JWS"
        }
        
        with self.private_key_path.open("rb") as f:
            priv = f.read()
            
        compact = jws.sign(
            json.dumps(payload),
            priv,
            algorithm=Algorithms.ES256,
            headers=headers
        )
        return compact

    @staticmethod
    def verify(compact_jws: str, public_key_pem: bytes) -> Dict[str, Any]:
        """
        Verify a JWS signature.
        
        Args:
            compact_jws: Compact JWS string to verify
            public_key_pem: Public key in PEM format
            
        Returns:
            Verified payload dictionary
        """
        data = jws.verify(compact_jws, public_key_pem, algorithms=[Algorithms.ES256])
        return json.loads(data)
