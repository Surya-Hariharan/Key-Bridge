import os
from pathlib import Path
from datetime import datetime
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization

BASE = Path(__file__).resolve().parents[1]
SECRETS = BASE / "secrets"
SECRETS.mkdir(parents=True, exist_ok=True)


def write_pem(path: Path, data: bytes):
    with path.open("wb") as f:
        f.write(data)


def gen_es256(kid: str):
    private_key = ec.generate_private_key(ec.SECP256R1())
    priv_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicKeyFormat.SubjectPublicKeyInfo,
    )
    write_pem(SECRETS / f"signing_{kid}_private.pem", priv_pem)
    write_pem(SECRETS / f"signing_{kid}_public.pem", pub_pem)


def main():
    kid = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    gen_es256(kid)
    print(f"Generated ES256 keypair with kid={kid} under {SECRETS}")


if __name__ == "__main__":
    main()
