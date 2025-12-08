import hashlib
from typing import Tuple


def vrh_tag(initiator_pub: bytes, responder_pub: bytes, seed: bytes, rounds: Tuple[int, int] = (8, 16)) -> bytes:
    """
    Variable-Round-Hash (VRH) per spec:
    - Deterministic rounds from seed within [R_MIN, R_MAX]
    - Iterative hashing over concatenated public keys
    Returns VRH tag bytes.
    """
    r_min, r_max = rounds
    if r_min <= 0 or r_max < r_min:
        raise ValueError("Invalid VRH rounds range")
    # Derive a deterministic round count from seed using SHA256
    h = hashlib.sha256(seed).digest()
    # Map first two bytes to an integer within [r_min, r_max]
    val = int.from_bytes(h[:2], "big")
    r = r_min + (val % (r_max - r_min + 1))

    data = initiator_pub + responder_pub
    tag = data
    for _ in range(r):
        tag = hashlib.sha256(tag).digest()
    return tag


def vrh_hex(initiator_pub: bytes, responder_pub: bytes, seed: bytes, rounds: Tuple[int, int] = (8, 16)) -> str:
    return vrh_tag(initiator_pub, responder_pub, seed, rounds).hex()
