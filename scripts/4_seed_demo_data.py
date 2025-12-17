import csv
import json
import secrets
import random
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.utils.password import hash_password

random.seed(42)

BASE = Path(__file__).resolve().parents[1]
SAMPLES = BASE / "data" / "samples"
EXPERIMENTS = BASE / "data" / "experiments"
SAMPLES.mkdir(parents=True, exist_ok=True)
EXPERIMENTS.mkdir(parents=True, exist_ok=True)

NUM_USERS = 25
SESSIONS_PER_USER = 3
FILE_SIZES = [514 * 1024, 685 * 1024, int(2.5 * 1024 * 1024), int(3.1 * 1024 * 1024)]
REPEATS = 3


def write_csv(path: Path, rows):
    if not rows:
        return
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def write_json(path: Path, obj):
    with path.open("w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2)


def gen_users():
    users = []
    now = datetime.utcnow()
    domains = ["example.com", "mail.test", "demo.org"]
    for i in range(1, NUM_USERS + 1):
        users.append({
            "user_id": i,
            "email": f"user{i}@{random.choice(domains)}",
            "password_hash": hash_password(f"DemoPassword{i}!"),
            "created_at": (now - timedelta(days=random.randint(0, 60))).isoformat() + "Z",
            "verified": random.choice([True, False]),
        })
    write_csv(SAMPLES / "users.csv", users)
    write_json(SAMPLES / "users.json", users)
    return users


def gen_sessions(users):
    sessions = []
    now = datetime.utcnow()
    for u in users:
        for _ in range(SESSIONS_PER_USER):
            sid = secrets.token_hex(16)
            created = now - timedelta(minutes=random.randint(0, 90))
            expires = created + timedelta(minutes=30)
            sessions.append({
                "session_id": sid,
                "owner_id": u["user_id"],
                "p": "ffdhe3072",
                "g": 2,
                "A_pub": secrets.token_hex(32),
                "B_pub": secrets.token_hex(32),
                "vrh_tag": secrets.token_hex(16),
                "created_at": created.isoformat() + "Z",
                "expires_at": expires.isoformat() + "Z",
                "status": random.choice(["pending", "complete", "expired"]),
            })
    write_csv(SAMPLES / "dh_sessions.csv", sessions)
    write_json(SAMPLES / "dh_sessions.json", sessions)
    return sessions


def gen_tokens(sessions):
    tokens = []
    now = datetime.utcnow()
    for s in sessions:
        tid = secrets.token_hex(16)
        issued = now - timedelta(minutes=random.randint(0, 90))
        expiry = issued + timedelta(minutes=15)
        delivered = issued + timedelta(minutes=random.randint(0, 5))
        used = random.choice([None, delivered + timedelta(minutes=random.randint(0, 5))])
        tokens.append({
            "token_id": tid,
            "token_blob": f"jws:{secrets.token_hex(32)}",
            "recipient_email": f"user{s['owner_id']}@example.com",
            "issued_at": issued.isoformat() + "Z",
            "expiry_at": expiry.isoformat() + "Z",
            "delivered_at": delivered.isoformat() + "Z",
            "used_at": None if used is None else used.isoformat() + "Z",
            "revoked": False,
        })
    write_csv(SAMPLES / "oob_tokens.csv", tokens)
    write_json(SAMPLES / "oob_tokens.json", tokens)
    return tokens


def gen_files(users, sessions):
    files_meta = []
    for size in FILE_SIZES:
        for r in range(REPEATS):
            owner = random.choice(users)["user_id"]
            session = random.choice(sessions)["session_id"]
            aad = secrets.token_hex(8)
            fname = f"plaintext_{size}_r{r+1}.bin"
            path = SAMPLES / fname
            rng = random.Random(12345 + size + r)
            with path.open("wb") as f:
                f.write(bytes(rng.getrandbits(8) for _ in range(size)))
            files_meta.append({
                "owner_id": owner,
                "session_id": session,
                "aad": aad,
                "nonce": secrets.token_hex(12),
                "ciphertext_path": str(path.relative_to(BASE)),
                "size_bytes": size,
                "repeat": r + 1,
            })
    write_csv(SAMPLES / "encrypted_files.csv", files_meta)
    write_json(SAMPLES / "encrypted_files.json", files_meta)


def gen_experiment_logs():
    rows = []
    now = datetime.utcnow()
    for i in range(50):
        rows.append({
            "ts": (now + timedelta(seconds=i)).isoformat() + "Z",
            "event": random.choice(["dh_initiate", "dh_complete", "token_create", "token_verify", "encrypt", "decrypt"]),
            "duration_ms": random.randint(2, 250),
            "status": random.choice(["ok", "fail"]),
        })
    write_csv(EXPERIMENTS / "demo_timings.csv", rows)


def main():
    users = gen_users()
    sessions = gen_sessions(users)
    _ = gen_tokens(sessions)
    gen_files(users, sessions)
    gen_experiment_logs()
    print("Synthetic demo data generated under data/samples and data/experiments.")


if __name__ == "__main__":
    main()
