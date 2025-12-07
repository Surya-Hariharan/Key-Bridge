# Enhanced Diffie-Hellman with Automated Signed OOB Key Delivery

## Purpose

Replicate the paper and implement the novelty: automated signed out-of-band (OOB) token delivery to safely convey S_B.

## Setup

1. Populate `.env` or `dev.env` with required vars (see `.env.example`).
2. Generate signing key: `python scripts/generate_keys.py` (stores in `secrets/`).
3. Start services:
   - `docker compose up --build`
4. Seed demo data: `python scripts/seed_demo_data.py`.
5. Start worker: `python -m backend.app.workers.email_worker`.

## Architecture

- Backend API (FastAPI) with DI, middleware, and services.
- Core crypto primitives in `src/` separate from service I/O.
- Redis queue for email token delivery; Postgres for persistence.

## Novelty

Automated signed OOB token:
- Encrypt-then-sign token payload (AES-GCM + JWS ES256), includes `kid` for rotation.
- Single-use, expiry-enforced, recipient-bound; audit logged.

## Experiments

Run notebooks under `notebooks/` to reproduce AES-GCM timings and DH strength.

## Tests

Run unit/integration tests with `scripts/run_tests.sh` (or Windows PowerShell equivalent).
