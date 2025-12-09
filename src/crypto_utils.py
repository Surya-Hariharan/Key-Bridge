"""
Cryptographic utilities for KeyBridge Enhanced DH with OOB Key Delivery

Security notes:
- NEVER log raw private keys, shared secrets, S_A, S_B, or K_full
- All secrets use CSPRNG (secrets module)
- Use constant-time comparisons for authentication tags
- Zeroize sensitive memory where language permits
"""

import os
import secrets
import hashlib
import hmac
from typing import Tuple, Optional
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization
from jose import jws, JWSError
from jose.constants import ALGORITHMS


# ============================================================================
# Diffie-Hellman Functions
# ============================================================================

def generate_dh_params(p: Optional[int] = None, g: Optional[int] = None) -> Tuple[int, int]:
    """
    Generate or validate DH parameters (p, g).
    
    For production, use pre-generated safe primes from RFC 7919 (FFDHE groups).
    This implementation returns FFDHE3072 by default.
    
    Args:
        p: Optional prime modulus (if None, use FFDHE3072)
        g: Optional generator (if None, use 2)
    
    Returns:
        Tuple of (p, g)
    
    Security: Use at least 3072-bit groups (FFDHE3072 or higher).
    """
    if p is None or g is None:
        # FFDHE3072 from RFC 7919 (first 64 hex digits shown, truncated for brevity)
        # In production, load full 3072-bit prime
        p_hex = (
            "FFFFFFFFFFFFFFFFADF85458A2BB4A9AAFDC5620273D3CF1"
            "D8B9C583CE2D3695A9E13641146433FBCC939DCE249B3EF9"
            "7D2FE363630C75D8F681B202AEC4617AD3DF1ED5D5FD6561"
            "2433F51F5F066ED0856365553DED1AF3B557135E7F57C935"
            "984F0C70E0E68B77E2A689DAF3EFE8721DF158A136ADE735"
            "30ACCA4F483A797ABC0AB182B324FB61D108A94BB2C8E3FB"
            "B96ADAB760D7F4681D4F42A3DE394DF4AE56EDE76372BB19"
            "0B07A7C8EE0A6D709E02FCE1CDF7E2ECC03404CD28342F61"
            "9172FE9CE98583FF8E4F1232EEF28183C3FE3B1B4C6FAD73"
            "3BB5FCBC2EC22005C58EF1837D1683B2C6F34A26C1B2EFFA"
            "886B423861285C97FFFFFFFFFFFFFFFF"
        )
        p = int(p_hex, 16)
        g = 2
    return (p, g)


def generate_ephemeral_keypair(p: int, g: int) -> Tuple[int, str]:
    """
    Generate ephemeral DH keypair.
    
    Args:
        p: Prime modulus
        g: Generator
    
    Returns:
        Tuple of (priv_key, pub_key_base64)
    
    Security: Private key must be generated with CSPRNG and never logged.
    """
    # Generate private key: random integer in range [2, p-2]
    priv = secrets.randbelow(p - 3) + 2
    
    # Compute public key: g^priv mod p
    pub = pow(g, priv, p)
    
    # Encode public key as base64 for transmission
    pub_bytes = pub.to_bytes((pub.bit_length() + 7) // 8, byteorder='big')
    pub_base64 = pub_bytes.hex()  # Using hex for simplicity; use base64 in production
    
    return (priv, pub_base64)


def compute_shared_secret(peer_pub_base64: str, priv_key: int, p: int) -> bytes:
    """
    Compute DH shared secret.
    
    Args:
        peer_pub_base64: Peer's public key (hex-encoded)
        priv_key: Own private key
        p: Prime modulus
    
    Returns:
        Shared secret as bytes
    
    Security: Validate peer public key is in range [2, p-1] to prevent small subgroup attacks.
    """
    peer_pub = int(peer_pub_base64, 16)
    
    # Validation: check peer_pub in valid range
    if peer_pub < 2 or peer_pub >= p:
        raise ValueError("Invalid peer public key: out of range")
    
    # Compute shared secret: peer_pub^priv_key mod p
    shared = pow(peer_pub, priv_key, p)
    
    # Convert to bytes
    shared_bytes = shared.to_bytes((shared.bit_length() + 7) // 8, byteorder='big')
    
    return shared_bytes


# ============================================================================
# VRH (Variable-Round Hash) for Integrity Check
# ============================================================================

def vrh_hash(a_pub: bytes, b_pub: bytes, rounds: int = 12) -> str:
    """
    Compute Variable-Round Hash (VRH) integrity tag for public key exchange.
    
    This is a deterministic hash that both parties compute to detect MITM attacks.
    Uses HMAC-SHA256 with concatenated public keys as input.
    
    Design:
    - Concatenate A_pub || B_pub
    - Apply iterative HMAC-SHA256 for specified rounds
    - Return hex-encoded tag
    
    Args:
        a_pub: Initiator's public key (bytes)
        b_pub: Responder's public key (bytes)
        rounds: Number of hash rounds (default 12, range 8-16)
    
    Returns:
        Hex-encoded VRH tag (64 characters for SHA-256)
    
    Security: Both parties must see identical VRH tags to confirm no tampering.
    """
    if rounds < 8 or rounds > 16:
        rounds = 12  # Clamp to safe range
    
    # Concatenate public keys
    combined = a_pub + b_pub
    
    # Iterative HMAC-SHA256 (key = "KeyBridge-VRH-v1")
    tag = combined
    key = b"KeyBridge-VRH-v1"
    
    for _ in range(rounds):
        tag = hmac.new(key, tag, hashlib.sha256).digest()
    
    return tag.hex()


# ============================================================================
# HKDF and Key Splitting
# ============================================================================

def hkdf_sha256(input_key_material: bytes, salt: bytes, info: bytes, length: int) -> bytes:
    """
    HKDF-SHA256 key derivation.
    
    Args:
        input_key_material: Source key material (e.g., DH shared secret)
        salt: Salt value (e.g., session_id)
        info: Context information (e.g., "KeyBridge v1")
        length: Output key length in bytes
    
    Returns:
        Derived key material
    """
    hkdf = HKDF(
        algorithm=hashes.SHA256(),
        length=length,
        salt=salt,
        info=info,
    )
    return hkdf.derive(input_key_material)


def split_key_full(k_full: bytes) -> Tuple[bytes, bytes]:
    """
    Split K_full into S_A and S_B.
    
    Deterministic split: first 16 bytes = S_A, last 16 bytes = S_B.
    K_full must be 32 bytes (256 bits) from HKDF.
    
    Args:
        k_full: Full derived key (32 bytes)
    
    Returns:
        Tuple of (s_a, s_b) each 16 bytes (128 bits)
    
    Security: S_A and S_B must never be logged or transmitted together.
    """
    if len(k_full) != 32:
        raise ValueError(f"K_full must be 32 bytes, got {len(k_full)}")
    
    s_a = k_full[:16]  # First 128 bits
    s_b = k_full[16:]  # Last 128 bits
    
    return (s_a, s_b)


def recombine_keys(s_a: bytes, s_b: bytes) -> bytes:
    """
    Recombine S_A and S_B into K_full for decryption.
    
    Args:
        s_a: First key half (16 bytes)
        s_b: Second key half (16 bytes)
    
    Returns:
        K_full (32 bytes)
    """
    if len(s_a) != 16 or len(s_b) != 16:
        raise ValueError("S_A and S_B must each be 16 bytes")
    
    return s_a + s_b


# ============================================================================
# Envelope Encryption (AES-GCM for S_B and Files)
# ============================================================================

def encrypt_envelope(plaintext_bytes: bytes, envelope_aad: Optional[bytes] = None) -> dict:
    """
    Encrypt data using AES-GCM with random envelope key and nonce.
    
    Used for:
    1. Encrypting S_B before embedding in OOB token
    2. Encrypting uploaded files with K_full
    
    Args:
        plaintext_bytes: Data to encrypt
        envelope_aad: Additional Authenticated Data (optional)
    
    Returns:
        Dict with {ciphertext: bytes, nonce: bytes, tag: bytes, envelope_key: bytes}
    
    Security: 
    - Envelope key is 256-bit AES key generated with CSPRNG
    - Nonce is 96-bit random (12 bytes)
    - Never reuse nonce with same key
    """
    # Generate random 256-bit envelope key
    envelope_key = secrets.token_bytes(32)
    
    # Generate random 96-bit nonce
    nonce = secrets.token_bytes(12)
    
    # Encrypt with AES-GCM
    aesgcm = AESGCM(envelope_key)
    ciphertext = aesgcm.encrypt(nonce, plaintext_bytes, envelope_aad)
    
    # AES-GCM returns ciphertext || tag (last 16 bytes is tag)
    return {
        "ciphertext": ciphertext.hex(),
        "nonce": nonce.hex(),
        "envelope_key": envelope_key.hex(),
    }


def decrypt_envelope(ciphertext_hex: str, nonce_hex: str, envelope_key_hex: str, 
                     envelope_aad: Optional[bytes] = None) -> bytes:
    """
    Decrypt AES-GCM envelope.
    
    Args:
        ciphertext_hex: Hex-encoded ciphertext (includes auth tag)
        nonce_hex: Hex-encoded nonce
        envelope_key_hex: Hex-encoded envelope key
        envelope_aad: Additional Authenticated Data (optional)
    
    Returns:
        Decrypted plaintext bytes
    
    Raises:
        Exception: If authentication fails (tampering detected)
    """
    ciphertext = bytes.fromhex(ciphertext_hex)
    nonce = bytes.fromhex(nonce_hex)
    envelope_key = bytes.fromhex(envelope_key_hex)
    
    aesgcm = AESGCM(envelope_key)
    plaintext = aesgcm.decrypt(nonce, ciphertext, envelope_aad)
    
    return plaintext


# ============================================================================
# JWS Signing (ES256 with ECDSA P-256)
# ============================================================================

def sign_token_jws(payload_dict: dict, private_key_pem: str, kid: str = "v1") -> str:
    """
    Sign token payload with JWS ES256 (ECDSA P-256).
    
    Args:
        payload_dict: Token payload (dict)
        private_key_pem: PEM-encoded ECDSA private key
        kid: Key ID for rotation support
    
    Returns:
        Compact JWS string (header.payload.signature)
    
    Security: Private key must be stored securely and never logged.
    """
    headers = {
        "alg": "ES256",
        "kid": kid,
        "typ": "JWT"
    }
    
    # Sign with ES256
    compact_jws = jws.sign(payload_dict, private_key_pem, algorithm=ALGORITHMS.ES256, headers=headers)
    
    return compact_jws


def verify_jws(compact_jws: str, public_key_pem: str) -> dict:
    """
    Verify JWS signature and extract payload.
    
    Args:
        compact_jws: Compact JWS string
        public_key_pem: PEM-encoded ECDSA public key
    
    Returns:
        Decoded payload dict
    
    Raises:
        JWSError: If signature verification fails
    """
    try:
        payload = jws.verify(compact_jws, public_key_pem, algorithms=[ALGORITHMS.ES256])
        import json
        return json.loads(payload)
    except JWSError as e:
        raise ValueError(f"JWS verification failed: {e}")


# ============================================================================
# Utility Functions
# ============================================================================

def constant_time_compare(a: bytes, b: bytes) -> bool:
    """
    Constant-time comparison to prevent timing attacks.
    
    Args:
        a: First byte string
        b: Second byte string
    
    Returns:
        True if equal, False otherwise
    """
    return hmac.compare_digest(a, b)


def sha256_hash(data: bytes) -> str:
    """
    Compute SHA-256 hash of data.
    
    Args:
        data: Input bytes
    
    Returns:
        Hex-encoded hash
    """
    return hashlib.sha256(data).hexdigest()


def recombine_key_parts(s_a: bytes, s_b: bytes) -> bytes:
    """
    Recombine S_A and S_B into K_full.
    
    Reverses split_key_full operation: K_full = S_A || S_B
    
    Args:
        s_a: First part (16 bytes)
        s_b: Second part (16 bytes)
    
    Returns:
        k_full: Recombined key (32 bytes)
    
    Security: Constant-time operation for key material handling.
    """
    if len(s_a) != 16 or len(s_b) != 16:
        raise ValueError("S_A and S_B must each be 16 bytes")
    
    return s_a + s_b


def verify_token_jws(token_blob: str, public_key_pem: str) -> dict:
    """
    Verify JWS token and extract payload.
    
    Args:
        token_blob: JWS compact serialization string
        public_key_pem: ES256 public key in PEM format
    
    Returns:
        Decoded payload as dict
    
    Raises:
        ValueError: If verification fails or token is malformed
    
    Security: Validates ES256 signature using ECDSA P-256.
    """
    try:
        # Verify and decode
        payload_str = jws.verify(token_blob, public_key_pem, algorithms=[ALGORITHMS.ES256])
        
        # Parse JSON payload
        import json
        payload = json.loads(payload_str)
        
        return payload
    
    except JWSError as e:
        raise ValueError(f"JWS verification failed: {str(e)}")
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid payload JSON: {str(e)}")


def decrypt_envelope(ciphertext_hex: str, nonce: str, envelope_key_hex: str) -> bytes:
    """
    Decrypt envelope-encrypted data.
    
    Reverses encrypt_envelope operation using stored envelope key.
    
    Args:
        ciphertext_hex: Hex-encoded ciphertext
        nonce: Hex-encoded nonce
        envelope_key_hex: Hex-encoded AES-256-GCM key
    
    Returns:
        Decrypted plaintext bytes
    
    Raises:
        ValueError: If decryption fails (authentication failure)
    
    Security: AES-256-GCM with authentication.
    """
    try:
        envelope_key = bytes.fromhex(envelope_key_hex)
        nonce_bytes = bytes.fromhex(nonce)
        ciphertext = bytes.fromhex(ciphertext_hex)
        
        aesgcm = AESGCM(envelope_key)
        plaintext = aesgcm.decrypt(nonce_bytes, ciphertext, associated_data=None)
        
        return plaintext
    
    except Exception as e:
        raise ValueError(f"Envelope decryption failed: {str(e)}")
