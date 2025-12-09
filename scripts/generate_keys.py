"""
Generate cryptographic keys for KeyBridge

Run this script to generate:
1. MASTER_KEY (256-bit AES key for encrypting S_A)
2. JWS signing keypair (ECDSA P-256 for ES256 signatures)
"""

import os
import secrets
import base64
from pathlib import Path
from datetime import datetime
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization

BASE = Path(__file__).resolve().parents[1]
SECRETS = BASE / "secrets"
SECRETS.mkdir(parents=True, exist_ok=True)


def generate_master_key() -> str:
    """Generate 256-bit master key."""
    key = secrets.token_bytes(32)
    return base64.b64encode(key).decode('utf-8')


def write_pem(path: Path, data: bytes):
    with path.open("wb") as f:
        f.write(data)
    # Set restrictive permissions (owner read/write only)
    try:
        os.chmod(path, 0o600)
    except Exception:
        pass  # Windows may not support chmod


def gen_es256(kid: str):
    private_key = ec.generate_private_key(ec.SECP256R1())
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    priv_path = SECRETS / f"signing-{kid}.pem"
    pub_path = SECRETS / f"signing-{kid}.pub.pem"
    
    write_pem(priv_path, priv_pem)
    write_pem(pub_path, pub_pem)
    
    # Public key can be more permissive
    try:
        os.chmod(pub_path, 0o644)
    except Exception:
        pass
    
    return (priv_path, pub_path)


def main():
    print("=" * 60)
    print("KeyBridge Cryptographic Key Generation")
    print("=" * 60)
    print()
    
    # Generate MASTER_KEY
    print("[1/2] Generating MASTER_KEY (256-bit AES key)...")
    master_key = generate_master_key()
    print(f"✓ MASTER_KEY: {master_key}")
    print()
    
    # Generate JWS keypair
    print("[2/2] Generating JWS signing keypair (ECDSA P-256)...")
    kid = input("Enter key ID (default: v1): ").strip() or "v1"
    
    priv_path, pub_path = gen_es256(kid)
    print(f"✓ Private key: {priv_path}")
    print(f"✓ Public key: {pub_path}")
    print()
    
    print("=" * 60)
    print("Add these to your config/dev.env file:")
    print("=" * 60)
    print(f"MASTER_KEY=base64:{master_key}")
    print(f"JWS_PRIVATE_KEY_PATH={priv_path}")
    print(f"JWS_PUBLIC_KEY_PATH={pub_path}")
    print(f"JWS_ACTIVE_KID={kid}")
    print()
    print("⚠️  SECURITY WARNING:")
    print("  - NEVER commit secrets/ directory to git")
    print("  - Add secrets/ to .gitignore")
    print("  - Restrict file permissions: chmod 600 secrets/*")
    print("  - Rotate keys periodically")
    print()


if __name__ == "__main__":
    main()
