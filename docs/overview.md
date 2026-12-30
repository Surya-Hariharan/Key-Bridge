# Key-Bridge overview

Key-Bridge is a server-mediated file transfer application. A registered sender invites a named verified recipient by email. The recipient signs in and uses the invitation code to join and request files. Flask encrypts each stored file and decrypts it for an authorized download. The application server and an operator with access to the wrapping keys are inside the confidentiality boundary.

Use the [README](../README.md) for setup, the [backend guide](architecture/backend.md) for the API and trust boundaries, and the [database guide](operations/database.md) for schema upgrades and recovery.

Production readiness depends on testing the actual deployment, including HTTPS, provider credentials, restore, backups, CI, and external dependency checks. No independent verification or performance benchmarks are supplied by the repository.
