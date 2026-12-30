# Development environment

Install Python 3.11, Node.js 22, and PostgreSQL 16. Create and activate a new .venv, then install requirements.txt. Copy the root .env.example to .env and supply the DB URL, SMTP settings, and unique secrets. Follow the [README](../../README.md) to initialize a newly created database and start the frontend and backend.

For an existing database run the upgrade command, without the bootstrap flag. Use the [database guide](../operations/database.md) to plan a backup and restore test before migrating real records.
