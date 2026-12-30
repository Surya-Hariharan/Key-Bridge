# Key-Bridge

<p align="center">
  <img src="docs/assets/key-bridge.svg" alt="Key-Bridge connects a sender and recipient through a server that stores encrypted files." width="900">
</p>

<p align="center">
  <a href="#-quick-start">Quick start</a> ·
  <a href="#-how-a-transfer-works">How transfers work</a> ·
  <a href="#-verification">Verification</a> ·
  <a href="#-repository-map">Repository map</a>
</p>

Key-Bridge is a React and Flask application for sending files to registered recipients. The sender selects a recipient and an expiry. The recipient signs in, enters the code sent to their email, and downloads the files while the transfer is active.

> [!IMPORTANT]
> **The Key-Bridge server receives and decrypts file contents.** This is server-side encryption at rest. The trust boundary includes the server, operators with access to wrapping keys, and the mail system that delivers invitation codes.

## 🔐 How a transfer works

```mermaid
flowchart LR
    A["Sender uploads files"] --> B["Flask encrypts files at rest"]
    B --> C["Ciphertext storage"]
    B --> D["PostgreSQL stores wrapped keys"]
    B --> E["Email carries the invitation code"]
    E --> F["Named recipient signs in and joins"]
    F --> G["Server issues a single-use download grant"]
    G --> H["Server decrypts and returns the file"]
    C -.-> H
    D -.-> H
    classDef people fill:#4338ca,color:#fff,stroke:#818cf8
    classDef storage fill:#065f46,color:#fff,stroke:#34d399
    classDef service fill:#86198f,color:#fff,stroke:#e879f9
    class A,F people
    class C,D storage
    class B,E,G,H service
```

<details>
<summary><strong>What travels between the browser, server, and mail relay?</strong></summary>

- The browser uploads file contents to Flask. Use HTTPS in deployed environments.
- Flask stores AES-GCM ciphertext and a wrapped key for each file. The browser receives a download grant. It does not receive the file-encryption key.
- The invitation code travels by email and is presented by the named recipient when joining or requesting file access. The server stores an invitation verifier. Pending email jobs can carry an encrypted copy of the code until delivery or expiry.
- Optional sender notes are encrypted in PostgreSQL and displayed to the signed-in recipient in Key Bridge. Invitation emails carry the code and transfer details. The server decrypts notes for authorized requests.
- The server rechecks recipient identity, expiry, revocation, and download limits when consuming a grant. A downloaded copy is outside the server’s control.

</details>

<details>
<summary><strong>Which capabilities are available?</strong></summary>

| Area | Behavior |
| --- | --- |
| Accounts | Email verification, sign-in, rotating refresh tokens, logout, and password reset |
| Transfers | Email invitations, encrypted in-app notes, multiple files, configurable expiry, and sender revocation |
| Downloads | Recipient-bound, single-use grants with expiry and download-limit checks |
| Operations | PostgreSQL migrations, queued invitation retries, file cleanup, and administrative activity records |
| Optional telemetry | Read-only InterceptX views restricted to administrators |

Older fingerprint, Diffie–Hellman demo, and split-key transfer routes have been retired. See the [backend architecture](docs/architecture/backend.md) and [audit remediation notes](docs/operations/audit-remediation.md) for the supported design and remaining work.

</details>

## 🚀 Quick start

The CI workflow targets Python 3.11, Node.js 22, and PostgreSQL 16. For local setup, create a new PostgreSQL database and configure a local SMTP capture service. Copy [the environment example](.env.example) to .env. Set DB_URL and configure the local relay. Generate independent JWT_SECRET and SESSION_SECRET values and a 32-byte hexadecimal MASTER_KEY. Keep that key and its ID stable while files exist.

<details>
<summary><strong>Set up the backend</strong></summary>

Create and activate a virtual environment.

```bash
python -m venv .venv
```

On PowerShell, run .\.venv\Scripts\Activate.ps1. On macOS or Linux, run source .venv/bin/activate. Then run:

```bash
python -m pip install -r requirements.txt
python scripts/migrate_database.py --bootstrap
python -m app.main
```

The API listens on http://127.0.0.1:5000. The bootstrap command requires a newly created empty database. The [configuration example](.env.example) lists the SMTP, CORS, storage, and rate-limit settings.

</details>

<details>
<summary><strong>Start the frontend</strong></summary>

```bash
cd frontend
npm ci
npm run dev
```

Vite serves the app at http://localhost:3000. Sign up with a test account and retrieve the code from the local SMTP capture service.

</details>

<details>
<summary><strong>Use Docker Compose for local development</strong></summary>

Set COMPOSE_DB_PASSWORD and COMPOSE_DB_URL in .env. Start [Compose](docker-compose.yml) with docker compose up --build. The API and MailHog UI are bound to loopback. Run the frontend separately and open http://127.0.0.1:8025 to inspect captured email. Use an empty Compose database for first initialization.

</details>

<details>
<summary><strong>Upgrade an existing installation</strong></summary>

Back up PostgreSQL, ciphertext, and wrapping-key configuration together. Stop writers and set DB_URL to the intended database.

```bash
python scripts/migrate_database.py
```

Existing login sessions and outstanding legacy registration codes must be renewed. For operator provisioning and rewrapping files, see the [database and recovery guide](docs/operations/database.md). Rotate any previously published credentials at their providers and review existing privileged accounts before going live.

</details>

## 🧪 Verification

```bash
python -m pip check
python -m unittest discover -s tests -v
```

Set KEYBRIDGE_TEST_DB_URL to a migrated disposable PostgreSQL database. The integration suite uses fixture accounts and files and intercepts outbound email. Run npm ci, npm run lint, and npm run build from frontend.

| Local check | Result |
| --- | --- |
| PostgreSQL integration | Seven tests passed on Python 3.13 and PostgreSQL 18, including admin permissions, account recovery, grant reuse, and file-key rotation |
| Browser and real SMTP on loopback | Registration, upload, invitation delivery, and download passed in Chromium. The test found wrapped key material in PostgreSQL and no synthetic file key in the transfer API responses or captured application logs. |
| Frontend | ESLint and the Vite production build passed. Vite reported a large bundle warning. |
| Dependency checks | npm audit and pip-audit reported no known vulnerabilities in the scanned dependencies at the time of testing. |
| Deployment | Compose configuration parsed. A running Compose deployment, public HTTPS, production SMTP, and external InterceptX were outside this local test. |

<details>
<summary><strong>Run the browser and log smoke test</strong></summary>

Install the [browser test dependencies](tests/browser/requirements.txt), then install Chromium with python -m playwright install chromium or set KEYBRIDGE_BROWSER_EXECUTABLE to a local Chromium-based browser. Set KEYBRIDGE_BROWSER_DB_URL to a **new empty loopback database**. Install frontend packages first.

```bash
python -m pip install -r tests/browser/requirements.txt
python -m tests.browser.transfer_smoke
```

The harness uses a loopback SMTP capture service and synthetic files and credentials. It checks registration, upload, invitation delivery, receiver download, a rejected grant replay, wrapped-key storage, and whether test secrets appear in browser, Vite, or backend logs. It exercises local HTTP and SMTP. Verify TLS, mail delivery, backups, and monitoring separately in the deployed environment.

</details>

## 🗂️ Repository map

| Directory | Responsibility |
| --- | --- |
| [app/api](app/api) | HTTP endpoints for accounts, transfers, files, admin, health, and monitoring |
| [app](app) | Flask assembly, feature services, PostgreSQL access, SMTP, and maintenance |
| [frontend/src](frontend/src) | React features, shared UI, route layout, and API clients |
| [database/migrations](database/migrations) | Numbered PostgreSQL migrations |
| [scripts](scripts) | Database setup, administrator provisioning, and file-key rotation |
| [tests](tests) | PostgreSQL-backed integration tests and optional browser verification |
| [docs](docs) | Architecture, setup, and operations |

[Frontend guide](docs/architecture/frontend.md) · [Backend guide](docs/architecture/backend.md) · [Database and recovery](docs/operations/database.md) · [License](LICENSE)
