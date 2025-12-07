# Enhanced DH + OOB Token Service

This repo provides a minimal FastAPI backend implementing a secure Diffie–Hellman session bootstrap with an out-of-band (OOB) single-use token delivered via email (MailHog for local dev). It’s designed for quick local runs and iterative development.

## Quickstart

- Requirements: Docker Desktop, Python 3.11 (optional for local run)

### Run via Docker Compose

```powershell
docker compose up -d
```

- API: `http://localhost:8000/health`
- MailHog UI: `http://localhost:8025`
- Redis: `localhost:6379`

### Local (no Docker)

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r .\backend\requirements.txt
python -m uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Optional worker:

```powershell
python .\backend\app\workers\email_worker.py
```

## Endpoints

- `GET /health`: Liveness check
- `POST /dh/initiate`: Begin DH session
   - Body: `{ "client_public_key": "<base64 x25519 pub>" }`
   - Returns: `{ "session_id": "<id>", "server_public_key": "<base64>" }`
- `POST /dh/complete`: Finish DH, derive keys, enqueue OOB token
   - Body: `{ "session_id": "<id>", "recipient_email": "user@example.com" }`
   - Returns: `{ "vrh_tag": "<tag>", "s_a_enc_ref": "<ref>" }`
- `POST /oob/verify`: Verify and consume OOB token
   - Body: `{ "token": "<token>" }`
   - Returns: `{ "valid": true|false, "reason": "expired|used|not_found|null" }`

## SMTP (MailHog)

- Worker resolves recipient from DB by token and sends via SMTP.
- Defaults: `SMTP_HOST=mailhog`, `SMTP_PORT=1025` (via compose).
- View emails at `http://localhost:8025`.

## Notes

- Persistence uses SQLite (`DB_URL=sqlite:///./local.db`) for local dev.
- DH uses X25519 and HKDF-SHA256 to derive `S_A` and `S_B` halves.
- Token is single-use and expires (default 15 minutes).
- This baseline is intended for iterative build-out (schemas, auth, rate limiting, migrations).
