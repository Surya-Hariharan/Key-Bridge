# Backend architecture

The [application factory](../../app/application.py) registers the [HTTP route modules](../../app/api). Feature services live under their respective packages in [app](../../app), and connection pooling lives in [database/postgres.py](../../app/database/postgres.py).

Flask serves authentication, transfers, profile, and administrative endpoints. PostgreSQL owns account and transfer state. The encrypted local store contains file ciphertext. SMTP carries registration codes and transfer invitations. [Transfer notes](../../app/transfers/notes.py) are stored in PostgreSQL as AES-256-GCM ciphertext bound to the session ID. The server derives the note key from its master key and decrypts notes for authorized app requests.

- POST /auth/register creates a pending standard-user registration. POST /auth/verify-otp binds a one-time code to that specific registration and atomically promotes the account. POST /auth/resend-otp replaces the challenge.
- POST /auth/login issues an access JWT and a rotating refresh JWT. POST /auth/refresh rotates the active credential. Reuse revokes the credential family. POST /auth/logout revokes the current family. Protected routes check current account state and the live family in PostgreSQL. Password reset uses POST /auth/password-reset/request and POST /auth/password-reset/confirm and invalidates existing login sessions.
- POST /sessions/create creates a transfer and can accept multipart files. POST /sessions/{id}/upload adds a file while the transfer is pending. POST /sessions/join activates the named receiver's transfer after checking the invitation.
- POST /sessions/{id}/access accepts the file ID and invitation code and returns an opaque grant. The receiver sends it in X-Download-Grant when requesting GET /sessions/{id}/download/{file_id}. Authorization, expiry, revocation, and quota are checked at redemption.
- POST /sessions/{id}/revoke-key revokes file access for the sender's transfer. The API serves downloaded content as an attachment and marks sensitive responses as non-cacheable.

Read-only InterceptX telemetry is optional, administrative, and disabled by default. It is not a transfer verification control. The previous fingerprint and DH endpoints, direct-mode session creation, separate fragment endpoints, and destructive web maintenance routes are unavailable in the supported service.

Run the WSGI service behind an HTTPS reverse proxy for staging. Set explicit allowed origins, secure SMTP, and a shared Redis limiter. Configure the proxy and network so clients cannot bypass limits or reach PostgreSQL or Redis. Enable scheduled maintenance for a designated process. The API serves /live for process liveness and /health for PostgreSQL and application-schema readiness. The Compose file describes local development.

Before serving real data, verify schema and runtime role separation, database restore, ciphertext restore, wrapping key recovery, provider-side secret rotation, and the deployed network and monitoring setup.
