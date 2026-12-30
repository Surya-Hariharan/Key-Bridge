# Database, storage, and recovery

Create the database outside the application. Run python scripts/migrate_database.py --bootstrap only against an empty database. For a previously provisioned Key-Bridge schema, run python scripts/migrate_database.py to apply additive upgrades. The migration command uses a database transaction and records applied versions. The application process performs no schema changes at startup. Use a privileged migration account and a separate restricted API account in deployed environments.

Migration files live in [database/migrations](../../database/migrations). Their numeric versions identify migration order and are recorded in the database.

PostgreSQL contains user and credential records, transfer state, file metadata, wrapped file keys, email outbox entries, and audit records. The ciphertext directory holds the encrypted bytes. A database trigger records file deletion work before the row is lost. Maintenance drains that queue and retries eligible invitations. Email uses at-least-once delivery. An interrupted SMTP response can cause an invitation to be resent.

## Backup and recovery

Back up PostgreSQL and the configured encrypted-file directory from the same recovery point. Keep wrapping keys and key IDs in a separately protected, recoverable store. Pause file writes and maintenance while taking a backup unless infrastructure can produce a consistent snapshot. Restore into an isolated environment first. Check the schema version, compare metadata to ciphertext, and decrypt representative authorized fixture files before promoting the restored system.

## Rewrap and rotate

With the service stopped, set a new MASTER_KEY and a distinct MASTER_KEY_ID. Supply the previous versions through PREVIOUS_MASTER_KEYS as a JSON object from ID to key hex. Run python -m scripts.rotate_file_keys with an explicitly selected DB_URL. This wraps supported legacy multipart file keys, updates old file envelopes, and removes old plaintext metadata once no unread file depends on it. The script leaves file ciphertext intact. Retain old keys until verification is complete and backups that need them have expired. Pending email envelopes can still depend on the old key until delivery or expiry.

Review older experimental transfers separately. Rows created against an unreleased or locally customized split-key schema may need export or a project-specific data migration. Use snapshots and fixture restore tests before any cleanup or key retirement.
